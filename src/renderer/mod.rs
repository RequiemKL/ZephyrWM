#![allow(dead_code)]
//! # Vulkan Renderer
//!
//! Собственный рендерер на чистом Vulkan через ash.

use ash::vk;
use log::info;
use winit::window::Window;
use winit::raw_window_handle::HasDisplayHandle;

pub mod swapchain;
use swapchain::SwapchainState;

// ============================================================================
// СТРУКТУРЫ УНИФОРМ
// ============================================================================

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct WindowUniforms {
    pub model_pos: [f32; 4],
    pub model_scale: [f32; 4],
    pub view: [[f32; 4]; 4],
    pub projection: [[f32; 4]; 4],
    pub color: [f32; 4],
}

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarItemUniform {
    pub position: [f32; 4],
    pub size: [f32; 4],
    pub color: [f32; 4],
    pub item_type_and_shape: [f32; 4],
}

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarUniform {
    pub position: [f32; 4],
    pub size: [f32; 4],
    pub background_color: [f32; 4],
    pub visible_and_pad: [f32; 4],
}

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],
    pub model_scale: [f32; 4],
    pub border_thickness: f32,
    pub corner_radius: f32,
    pub glow_radius: f32,
    pub aspect_ratio: f32,
    pub border_color: [f32; 4],
    pub header_color: [f32; 4],
    pub glow_color: [f32; 4],
    pub view: [[f32; 4]; 4],
    pub projection: [[f32; 4]; 4],
    pub toolbar: ToolbarUniform,
    pub toolbar_items: [ToolbarItemUniform; 16],
    pub toolbar_items_count_and_pad: [f32; 4],
}

// ============================================================================
// VULKAN RENDERER
// ============================================================================

pub struct Renderer {
    pub entry: ash::Entry,
    pub instance: ash::Instance,
    pub physical_device: vk::PhysicalDevice,
    pub device: ash::Device,
    pub queue: vk::Queue,
    pub queue_family_index: u32,
    pub command_pool: vk::CommandPool,
    pub command_buffer: vk::CommandBuffer,
    pub swapchain: Option<SwapchainState>,
}

impl Renderer {
    pub fn new(window: &Window) -> Result<Self, String> {
        info!("🏗️ Инициализация Vulkan рендерера...");
        
        let entry = unsafe { ash::Entry::load() }
            .map_err(|e| format!("Не удалось загрузить Vulkan: {}", e))?;
        
        let app_name = c"ZephyrWM";
        let engine_name = c"ZephyrEngine";
        
        let app_info = vk::ApplicationInfo::default()
            .application_name(app_name)
            .application_version(vk::make_api_version(0, 1, 0, 0))
            .engine_name(engine_name)
            .engine_version(vk::make_api_version(0, 1, 0, 0))
            .api_version(vk::API_VERSION_1_2);
        
        // Extensions для surface (нужны для ash-window)
        let surface_extensions = ash_window::enumerate_required_extensions(
            window.display_handle().map_err(|e| e.to_string())?.as_raw(),
        ).map_err(|e| format!("Не удалось получить surface extensions: {}", e))?;
        
        // surface_extensions уже Vec<*const i8>, просто копируем
        let extension_names: Vec<*const i8> = surface_extensions.to_vec();
        
        let instance_create_info = vk::InstanceCreateInfo::default()
            .application_info(&app_info)
            .enabled_extension_names(&extension_names);
        
        let instance = unsafe { entry.create_instance(&instance_create_info, None) }
            .map_err(|e| format!("Не удалось создать instance: {}", e))?;
        
        let physical_devices = unsafe { instance.enumerate_physical_devices() }
            .map_err(|e| format!("Не удалось получить GPU: {}", e))?;
        
        let physical_device = physical_devices.into_iter().next()
            .ok_or_else(|| "Не найдено подходящего GPU".to_string())?;
        
        let queue_family_properties = unsafe { 
            instance.get_physical_device_queue_family_properties(physical_device) 
        };
        
        let queue_family_index = queue_family_properties.iter()
            .position(|props| props.queue_flags.contains(vk::QueueFlags::GRAPHICS))
            .ok_or_else(|| "Не найдена graphics queue family".to_string())? as u32;
        
        let priority = [1.0f32];
        let queue_create_info = vk::DeviceQueueCreateInfo::default()
            .queue_family_index(queue_family_index)
            .queue_priorities(&priority);
        
        let device_extensions = [
            ash::khr::swapchain::NAME.as_ptr(),
            ash::ext::external_memory_dma_buf::NAME.as_ptr(),
            ash::khr::external_memory_fd::NAME.as_ptr(),
        ];
        
        let device_create_info = vk::DeviceCreateInfo::default()
            .queue_create_infos(std::slice::from_ref(&queue_create_info))
            .enabled_extension_names(&device_extensions);
        
        let device = unsafe { instance.create_device(physical_device, &device_create_info, None) }
            .map_err(|e| format!("Не удалось создать device: {}", e))?;
        
        let queue = unsafe { device.get_device_queue(queue_family_index, 0) };
        
        let pool_create_info = vk::CommandPoolCreateInfo::default()
            .queue_family_index(queue_family_index)
            .flags(vk::CommandPoolCreateFlags::RESET_COMMAND_BUFFER);
        
        let command_pool = unsafe { device.create_command_pool(&pool_create_info, None) }
            .map_err(|e| format!("Не удалось создать command pool: {}", e))?;
        
        // Создаем command buffer
        let alloc_info = vk::CommandBufferAllocateInfo::default()
            .command_pool(command_pool)
            .level(vk::CommandBufferLevel::PRIMARY)
            .command_buffer_count(1);
        
        let command_buffers = unsafe { device.allocate_command_buffers(&alloc_info) }
            .map_err(|e| format!("Не удалось выделить command buffer: {}", e))?;
        let command_buffer = command_buffers[0];
        
        info!("✅ Vulkan рендерер инициализирован");
        
        // Создаем swapchain
        let swapchain = SwapchainState::new(&entry, &instance, &device, physical_device, queue_family_index, window)?;
        
        Ok(Self {
            entry,
            instance,
            physical_device,
            device,
            queue,
            queue_family_index,
            command_pool,
            command_buffer,
            swapchain: Some(swapchain),
        })
    }

    pub fn resize(&mut self, width: u32, height: u32) {
        info!("📐 Resize вызван: {}x{}", width, height);
        // TODO: Recreate swapchain
    }

    pub fn render(&mut self) {
        let swapchain = match &self.swapchain {
            Some(s) => s,
            None => return,
        };
        
        // Ждем, пока предыдущий кадр завершится
        unsafe {
            self.device.wait_for_fences(&[swapchain.in_flight_fence], true, u64::MAX)
                .expect("Ошибка ожидания fence");
            self.device.reset_fences(&[swapchain.in_flight_fence])
                .expect("Ошибка сброса fence");
        }
        
        // Acquire next image
        let (image_index, _) = unsafe {
            swapchain.swapchain_loader.acquire_next_image(
                swapchain.swapchain,
                u64::MAX,
                swapchain.image_available_semaphore,
                vk::Fence::null(),
            ).expect("Не удалось acquire next image")
        };
        
        // Записываем команды
        let begin_info = vk::CommandBufferBeginInfo::default();
        unsafe {
            self.device.begin_command_buffer(self.command_buffer, &begin_info)
                .expect("Не удалось начать command buffer");
        }
        
        // Begin render pass с clearColor
        let clear_color = vk::ClearValue {
            color: vk::ClearColorValue { float32: [0.05, 0.05, 0.15, 1.0] }, // Темно-синий
        };
        
        let render_pass_begin = vk::RenderPassBeginInfo::default()
            .render_pass(swapchain.render_pass)
            .framebuffer(swapchain.framebuffers[image_index as usize])
            .render_area(vk::Rect2D {
                offset: vk::Offset2D { x: 0, y: 0 },
                extent: swapchain.extent,
            })
            .clear_values(std::slice::from_ref(&clear_color));
        
        unsafe {
            self.device.cmd_begin_render_pass(
                self.command_buffer,
                &render_pass_begin,
                vk::SubpassContents::INLINE,
            );
            
            // Здесь будут draw calls (пока пусто)
            
            self.device.cmd_end_render_pass(self.command_buffer);
        }
        
        // End command buffer
        unsafe {
            self.device.end_command_buffer(self.command_buffer)
                .expect("Не удалось закончить command buffer");
        }
        
        // Submit
        let wait_semaphores = [swapchain.image_available_semaphore];
        let signal_semaphores = [swapchain.render_finished_semaphore];
        let wait_stages = [vk::PipelineStageFlags::COLOR_ATTACHMENT_OUTPUT];
        let command_buffers = [self.command_buffer];
        
        let submit_info = vk::SubmitInfo::default()
            .wait_semaphores(&wait_semaphores)
            .wait_dst_stage_mask(&wait_stages)
            .command_buffers(&command_buffers)
            .signal_semaphores(&signal_semaphores);
        
        unsafe {
            self.device.queue_submit(self.queue, &[submit_info], swapchain.in_flight_fence)
                .expect("Не удалось submit queue");
        }
        
        // Present
        let swapchains_arr = [swapchain.swapchain];
        let image_indices_arr = [image_index];
        let present_info = vk::PresentInfoKHR::default()
            .wait_semaphores(&signal_semaphores)
            .swapchains(&swapchains_arr)
            .image_indices(&image_indices_arr);
        
        unsafe {
            swapchain.swapchain_loader.queue_present(self.queue, &present_info)
                .expect("Не удалось present");
        }
    }

    pub fn update_window_uniforms(&mut self, _uniforms: WindowUniforms) {
        // TODO
    }

    pub fn update_chrome_uniforms(&mut self, _uniforms: ChromeUniforms) {
        // TODO
    }
}

impl Drop for Renderer {
    fn drop(&mut self) {
        info!("🗑️ Освобождаем Vulkan рендерер");
        unsafe {
            self.device.device_wait_idle().ok();
            
            if let Some(swapchain) = &self.swapchain {
                for &fb in &swapchain.framebuffers {
                    self.device.destroy_framebuffer(fb, None);
                }
                for &view in &swapchain.image_views {
                    self.device.destroy_image_view(view, None);
                }
                self.device.destroy_render_pass(swapchain.render_pass, None);
                swapchain.swapchain_loader.destroy_swapchain(swapchain.swapchain, None);
                self.device.destroy_semaphore(swapchain.image_available_semaphore, None);
                self.device.destroy_semaphore(swapchain.render_finished_semaphore, None);
                self.device.destroy_fence(swapchain.in_flight_fence, None);
                swapchain.surface_loader.destroy_surface(swapchain.surface, None);
            }
            
            self.device.destroy_command_pool(self.command_pool, None);
            self.device.destroy_device(None);
            self.instance.destroy_instance(None);
        }
    }
}
