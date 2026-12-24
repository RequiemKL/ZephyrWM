//! # Swapchain и Render Pass
//!
//! Управляет выводом на экран через Vulkan Swapchain.

#![allow(dead_code)]

use ash::vk;
use log::info;
use winit::window::Window;
use winit::raw_window_handle::{HasDisplayHandle, HasWindowHandle};

pub struct SwapchainState {
    pub surface: vk::SurfaceKHR,
    pub surface_loader: ash::khr::surface::Instance,
    pub swapchain_loader: ash::khr::swapchain::Device,
    pub swapchain: vk::SwapchainKHR,
    pub images: Vec<vk::Image>,
    pub image_views: Vec<vk::ImageView>,
    pub format: vk::SurfaceFormatKHR,
    pub extent: vk::Extent2D,
    pub render_pass: vk::RenderPass,
    pub framebuffers: Vec<vk::Framebuffer>,
    pub current_image_index: u32,
    pub image_available_semaphore: vk::Semaphore,
    pub render_finished_semaphore: vk::Semaphore,
    pub in_flight_fence: vk::Fence,
}

impl SwapchainState {
    pub fn new(
        entry: &ash::Entry,
        instance: &ash::Instance,
        device: &ash::Device,
        physical_device: vk::PhysicalDevice,
        queue_family_index: u32,
        window: &Window,
    ) -> Result<Self, String> {
        info!("🏗️ Создаем Swapchain...");
        
        let surface_loader = ash::khr::surface::Instance::new(entry, instance);
        
        let surface = unsafe {
            ash_window::create_surface(
                entry,
                instance,
                window.display_handle().map_err(|e| e.to_string())?.as_raw(),
                window.window_handle().map_err(|e| e.to_string())?.as_raw(),
                None,
            )
        }.map_err(|e| format!("Не удалось создать surface: {}", e))?;
        
        info!("✅ Surface создан");
        
        let supported = unsafe {
            surface_loader.get_physical_device_surface_support(
                physical_device,
                queue_family_index,
                surface,
            )
        }.map_err(|e| format!("Ошибка проверки present support: {}", e))?;
        
        if !supported {
            return Err("Queue family не поддерживает present".to_string());
        }
        
        let formats = unsafe {
            surface_loader.get_physical_device_surface_formats(physical_device, surface)
        }.map_err(|e| format!("Не удалось получить surface formats: {}", e))?;
        
        let format = *formats.iter()
            .find(|f| f.format == vk::Format::B8G8R8A8_UNORM || f.format == vk::Format::R8G8B8A8_UNORM)
            .unwrap_or(&formats[0]);
        
        info!("✅ Выбран формат surface: {:?}", format.format);
        
        let present_modes = unsafe {
            surface_loader.get_physical_device_surface_present_modes(physical_device, surface)
        }.map_err(|e| format!("Не удалось получить present modes: {}", e))?;
        
        let present_mode = present_modes.into_iter()
            .find(|&m| m == vk::PresentModeKHR::MAILBOX)
            .unwrap_or(vk::PresentModeKHR::FIFO);
        
        info!("✅ Выбран present mode: {:?}", present_mode);
        
        let capabilities = unsafe {
            surface_loader.get_physical_device_surface_capabilities(physical_device, surface)
        }.map_err(|e| format!("Не удалось получить surface capabilities: {}", e))?;
        
        let size = window.inner_size();
        let extent = if capabilities.current_extent.width != u32::MAX {
            capabilities.current_extent
        } else {
            vk::Extent2D {
                width: size.width.clamp(capabilities.min_image_extent.width, capabilities.max_image_extent.width),
                height: size.height.clamp(capabilities.min_image_extent.height, capabilities.max_image_extent.height),
            }
        };
        
        info!("✅ Extent: {}x{}", extent.width, extent.height);
        
        let swapchain_loader = ash::khr::swapchain::Device::new(instance, device);
        
        let swapchain_create_info = vk::SwapchainCreateInfoKHR::default()
            .surface(surface)
            .min_image_count(capabilities.min_image_count + 1)
            .image_format(format.format)
            .image_color_space(format.color_space)
            .image_extent(extent)
            .image_array_layers(1)
            .image_usage(vk::ImageUsageFlags::COLOR_ATTACHMENT)
            .image_sharing_mode(vk::SharingMode::EXCLUSIVE)
            .pre_transform(capabilities.current_transform)
            .composite_alpha(vk::CompositeAlphaFlagsKHR::OPAQUE)
            .present_mode(present_mode)
            .clipped(true);
        
        let swapchain = unsafe {
            swapchain_loader.create_swapchain(&swapchain_create_info, None)
        }.map_err(|e| format!("Не удалось создать swapchain: {}", e))?;
        
        info!("✅ Swapchain создан");
        
        let images = unsafe {
            swapchain_loader.get_swapchain_images(swapchain)
        }.map_err(|e| format!("Не удалось получить swapchain images: {}", e))?;
        
        let image_views: Vec<vk::ImageView> = images.iter().map(|&image| {
            let create_info = vk::ImageViewCreateInfo::default()
                .image(image)
                .view_type(vk::ImageViewType::TYPE_2D)
                .format(format.format)
                .components(vk::ComponentMapping {
                    r: vk::ComponentSwizzle::IDENTITY,
                    g: vk::ComponentSwizzle::IDENTITY,
                    b: vk::ComponentSwizzle::IDENTITY,
                    a: vk::ComponentSwizzle::IDENTITY,
                })
                .subresource_range(vk::ImageSubresourceRange {
                    aspect_mask: vk::ImageAspectFlags::COLOR,
                    base_mip_level: 0,
                    level_count: 1,
                    base_array_layer: 0,
                    layer_count: 1,
                });
            
            unsafe { device.create_image_view(&create_info, None) }
                .expect("Не удалось создать image view")
        }).collect();
        
        info!("✅ Создано {} image views", image_views.len());
        
        let color_attachment = vk::AttachmentDescription::default()
            .format(format.format)
            .samples(vk::SampleCountFlags::TYPE_1)
            .load_op(vk::AttachmentLoadOp::CLEAR)
            .store_op(vk::AttachmentStoreOp::STORE)
            .stencil_load_op(vk::AttachmentLoadOp::DONT_CARE)
            .stencil_store_op(vk::AttachmentStoreOp::DONT_CARE)
            .initial_layout(vk::ImageLayout::UNDEFINED)
            .final_layout(vk::ImageLayout::PRESENT_SRC_KHR);
        
        let color_attachment_ref = vk::AttachmentReference::default()
            .attachment(0)
            .layout(vk::ImageLayout::COLOR_ATTACHMENT_OPTIMAL);
        
        let subpass = vk::SubpassDescription::default()
            .pipeline_bind_point(vk::PipelineBindPoint::GRAPHICS)
            .color_attachments(std::slice::from_ref(&color_attachment_ref));
        
        let dependency = vk::SubpassDependency::default()
            .src_subpass(vk::SUBPASS_EXTERNAL)
            .dst_subpass(0)
            .src_stage_mask(vk::PipelineStageFlags::COLOR_ATTACHMENT_OUTPUT)
            .dst_stage_mask(vk::PipelineStageFlags::COLOR_ATTACHMENT_OUTPUT)
            .src_access_mask(vk::AccessFlags::empty())
            .dst_access_mask(vk::AccessFlags::COLOR_ATTACHMENT_WRITE);
        
        let render_pass_info = vk::RenderPassCreateInfo::default()
            .attachments(std::slice::from_ref(&color_attachment))
            .subpasses(std::slice::from_ref(&subpass))
            .dependencies(std::slice::from_ref(&dependency));
        
        let render_pass = unsafe {
            device.create_render_pass(&render_pass_info, None)
        }.map_err(|e| format!("Не удалось создать render pass: {}", e))?;
        
        info!("✅ Render Pass создан");
        
        let framebuffers: Vec<vk::Framebuffer> = image_views.iter().map(|&view| {
            let attachments = [view];
            let framebuffer_info = vk::FramebufferCreateInfo::default()
                .render_pass(render_pass)
                .attachments(&attachments)
                .width(extent.width)
                .height(extent.height)
                .layers(1);
            
            unsafe { device.create_framebuffer(&framebuffer_info, None) }
                .expect("Не удалось создать framebuffer")
        }).collect();
        
        info!("✅ Создано {} framebuffers", framebuffers.len());
        
        let semaphore_info = vk::SemaphoreCreateInfo::default();
        let image_available_semaphore = unsafe {
            device.create_semaphore(&semaphore_info, None)
        }.expect("Не удалось создать semaphore");
        
        let render_finished_semaphore = unsafe {
            device.create_semaphore(&semaphore_info, None)
        }.expect("Не удалось создать semaphore");
        
        let fence_info = vk::FenceCreateInfo::default()
            .flags(vk::FenceCreateFlags::SIGNALED);
        let in_flight_fence = unsafe {
            device.create_fence(&fence_info, None)
        }.expect("Не удалось создать fence");
        
        info!("✅ Sync primitives созданы");
        
        Ok(Self {
            surface,
            surface_loader,
            swapchain_loader,
            swapchain,
            images,
            image_views,
            format,
            extent,
            render_pass,
            framebuffers,
            current_image_index: 0,
            image_available_semaphore,
            render_finished_semaphore,
            in_flight_fence,
        })
    }
    
    pub fn recreate(&mut self, _device: &ash::Device, _physical_device: vk::PhysicalDevice, _queue_family_index: u32, _window: &Window) -> Result<(), String> {
        info!("🔄 Пересоздание swapchain (заглушка)");
        Ok(())
    }
}

impl Drop for SwapchainState {
    fn drop(&mut self) {
        info!("🗑️ Освобождаем SwapchainState (ресурсы освобождаются в Renderer::drop)");
    }
}
