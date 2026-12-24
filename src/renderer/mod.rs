#![allow(dead_code)]
//! # Vulkan Renderer
//!
//! Собственный рендерер на чистом Vulkan через ash.

use ash::vk;
use log::info;
use winit::window::Window;
use crate::zbridge::dmabuf_import::ImportedDmaBuf;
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
// DMA-BUF TEXTURE (VkImageView + VkSampler)
// ============================================================================

pub struct DmaBufTexture {
    pub image_view: vk::ImageView,
    pub sampler: vk::Sampler,
    device: ash::Device,
    // ВАЖНО: dmabuf должен быть последним полем, чтобы Drop вызывался ПОСЛЕ удаления view/sampler!
    pub dmabuf: crate::zbridge::dmabuf_import::ImportedDmaBuf,
}

impl DmaBufTexture {
    /// Создаёт texture view и sampler для импортированного DMA-BUF
    pub fn new(device: &ash::Device, dmabuf: crate::zbridge::dmabuf_import::ImportedDmaBuf) -> Result<Self, String> {
        info!("🎨 Создаём DmaBufTexture для DMA-BUF {}x{}...", dmabuf.width, dmabuf.height);
        
        // Создаём VkImageView
        let view_create_info = vk::ImageViewCreateInfo::default()
            .image(dmabuf.image)
            .view_type(vk::ImageViewType::TYPE_2D)
            .format(dmabuf.format)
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
        
        let image_view = unsafe { device.create_image_view(&view_create_info, None) }
            .map_err(|e| format!("Не удалось создать image view: {}", e))?;
        
        // Создаём VkSampler
        let sampler_create_info = vk::SamplerCreateInfo::default()
            .mag_filter(vk::Filter::LINEAR)
            .min_filter(vk::Filter::LINEAR)
            .mipmap_mode(vk::SamplerMipmapMode::LINEAR)
            .address_mode_u(vk::SamplerAddressMode::CLAMP_TO_EDGE)
            .address_mode_v(vk::SamplerAddressMode::CLAMP_TO_EDGE)
            .address_mode_w(vk::SamplerAddressMode::CLAMP_TO_EDGE)
            .anisotropy_enable(false)
            .border_color(vk::BorderColor::INT_OPAQUE_BLACK)
            .unnormalized_coordinates(false)
            .compare_enable(false)
            .compare_op(vk::CompareOp::ALWAYS);
        
        let sampler = unsafe { device.create_sampler(&sampler_create_info, None) }
            .map_err(|e| format!("Не удалось создать sampler: {}", e))?;
        
        info!("✅ DmaBufTexture создан (image_view={:?}, sampler={:?})", image_view, sampler);
        
        Ok(Self {
            image_view,
            sampler,
            device: device.clone(),
            dmabuf, // Move ownership! Image will live as long as this texture.
        })
    }
}

impl Drop for DmaBufTexture {
    fn drop(&mut self) {
        info!("🗑️ Освобождаем DmaBufTexture");
        unsafe {
            self.device.destroy_sampler(self.sampler, None);
            self.device.destroy_image_view(self.image_view, None);
        }
    }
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
    pub shader_module_vert: Option<vk::ShaderModule>,
    pub shader_module_frag: Option<vk::ShaderModule>,
    pub descriptor_set_layout: Option<vk::DescriptorSetLayout>,
    pub pipeline_layout: Option<vk::PipelineLayout>,
    pub pipeline: Option<vk::Pipeline>,
    pub descriptor_pool: Option<vk::DescriptorPool>,
    pub descriptor_set: Option<vk::DescriptorSet>,
    pub vertex_buffer: Option<vk::Buffer>,
    pub vertex_buffer_memory: Option<vk::DeviceMemory>,
    pub current_texture: Option<DmaBufTexture>,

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
        
        // setup_texture_pipeline() вызывается отдельно после создания Renderer
        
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
            shader_module_vert: None,
            shader_module_frag: None,
            descriptor_set_layout: None,
            pipeline_layout: None,
            pipeline: None,
            descriptor_pool: None,
            descriptor_set: None,
            vertex_buffer: None,
            vertex_buffer_memory: None,
            current_texture: None,
        })
    }

    pub fn resize(&mut self, width: u32, height: u32) {
        info!("📐 Resize вызван: {}x{}", width, height);
        // TODO: Recreate swapchain
    }

    pub fn render(&mut self) {
        // Копируем нужные значения из swapchain в локальные переменные,
        // чтобы не держать borrow на self.swapchain во время draw_texture_quad
        let (in_flight_fence, image_available_semaphore, render_finished_semaphore,
             swapchain_loader, swapchain_handle, extent, render_pass, framebuffers) = {
            let swapchain = match &self.swapchain {
                Some(s) => s,
                None => return,
            };
            (
                swapchain.in_flight_fence,
                swapchain.image_available_semaphore,
                swapchain.render_finished_semaphore,
                swapchain.swapchain_loader.clone(),
                swapchain.swapchain,
                swapchain.extent,
                swapchain.render_pass,
                swapchain.framebuffers.clone(),
            )
        };
        
        // Ждем, пока предыдущий кадр завершится
        unsafe {
            self.device.wait_for_fences(&[in_flight_fence], true, u64::MAX)
                .expect("Ошибка ожидания fence");
            self.device.reset_fences(&[in_flight_fence])
                .expect("Ошибка сброса fence");
        }
        
        // Acquire next image
        let (image_index, _) = unsafe {
            swapchain_loader.acquire_next_image(
                swapchain_handle,
                u64::MAX,
                image_available_semaphore,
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
            .render_pass(render_pass)
            .framebuffer(framebuffers[image_index as usize])
            .render_area(vk::Rect2D {
                offset: vk::Offset2D { x: 0, y: 0 },
                extent: extent,
            })
            .clear_values(std::slice::from_ref(&clear_color));
        
        unsafe {
            self.device.cmd_begin_render_pass(
                self.command_buffer,
                &render_pass_begin,
                vk::SubpassContents::INLINE,
            );
            
            // Здесь будут draw calls (пока пусто)
            
        // 🆕 Отрисовываем текстуру DMA-BUF, если она есть
        if let Some(ref texture) = self.current_texture {
            let image_view = texture.image_view;
            let sampler = texture.sampler;
            self.draw_texture_quad(image_view, sampler);
        }
            self.device.cmd_end_render_pass(self.command_buffer);
        }
        
        // End command buffer
        unsafe {
            self.device.end_command_buffer(self.command_buffer)
                .expect("Не удалось закончить command buffer");
        }
        
        // Submit
        let wait_semaphores = [image_available_semaphore];
        let signal_semaphores = [render_finished_semaphore];
        let wait_stages = [vk::PipelineStageFlags::COLOR_ATTACHMENT_OUTPUT];
        let command_buffers = [self.command_buffer];
        
        let submit_info = vk::SubmitInfo::default()
            .wait_semaphores(&wait_semaphores)
            .wait_dst_stage_mask(&wait_stages)
            .command_buffers(&command_buffers)
            .signal_semaphores(&signal_semaphores);
        
        unsafe {
            self.device.queue_submit(self.queue, &[submit_info], in_flight_fence)
                .expect("Не удалось submit queue");
        }
        
        // Present
        let swapchains_arr = [swapchain_handle];
        let image_indices_arr = [image_index];
        let present_info = vk::PresentInfoKHR::default()
            .wait_semaphores(&signal_semaphores)
            .swapchains(&swapchains_arr)
            .image_indices(&image_indices_arr);
        
        unsafe {
            swapchain_loader.queue_present(self.queue, &present_info)
                .expect("Не удалось present");
        }
    }

    /// Создаёт DmaBufTexture для импортированного DMA-BUF
    pub fn create_texture_view(&self, dmabuf: crate::zbridge::dmabuf_import::ImportedDmaBuf) -> Result<DmaBufTexture, String> {
        DmaBufTexture::new(&self.device, dmabuf)
    }

    /// Создаёт Graphics Pipeline, Descriptor Set и Vertex Buffer для отрисовки текстуры
    pub fn setup_texture_pipeline(&mut self) -> Result<(), String> {
        info!("🏗️ Настройка Graphics Pipeline для текстур...");
        
        // 1. Загружаем SPIR-V шейдеры
        let vert_spv = std::fs::read("src/shaders/spirv/texture.vert.spv")
            .map_err(|e| format!("Не удалось прочитать vertex shader: {}", e))?;
        let frag_spv = std::fs::read("src/shaders/spirv/texture.frag.spv")
            .map_err(|e| format!("Не удалось прочитать fragment shader: {}", e))?;
        
        let vert_code: Vec<u32> = vert_spv.chunks(4).map(|c| {
            u32::from_le_bytes([c[0], c[1], c[2], c[3]])
        }).collect();
        let frag_code: Vec<u32> = frag_spv.chunks(4).map(|c| {
            u32::from_le_bytes([c[0], c[1], c[2], c[3]])
        }).collect();
        
        let vert_create_info = vk::ShaderModuleCreateInfo::default().code(&vert_code);
        let vert_module = unsafe { self.device.create_shader_module(&vert_create_info, None) }
            .map_err(|e| format!("Не удалось создать vertex shader module: {}", e))?;
            
        let frag_create_info = vk::ShaderModuleCreateInfo::default().code(&frag_code);
        let frag_module = unsafe { self.device.create_shader_module(&frag_create_info, None) }
            .map_err(|e| format!("Не удалось создать fragment shader module: {}", e))?;
            
        self.shader_module_vert = Some(vert_module);
        self.shader_module_frag = Some(frag_module);
        info!("✅ Шейдеры загружены");
        
        // 2. Создаём Descriptor Set Layout
        let binding = vk::DescriptorSetLayoutBinding::default()
            .binding(0)
            .descriptor_type(vk::DescriptorType::COMBINED_IMAGE_SAMPLER)
            .descriptor_count(1)
            .stage_flags(vk::ShaderStageFlags::FRAGMENT);
            
        let layout_create_info = vk::DescriptorSetLayoutCreateInfo::default()
            .bindings(std::slice::from_ref(&binding));
            
        let dsl = unsafe { self.device.create_descriptor_set_layout(&layout_create_info, None) }
            .map_err(|e| format!("Не удалось создать descriptor set layout: {}", e))?;
        self.descriptor_set_layout = Some(dsl);
            
        // 3. Создаём Pipeline Layout
        let pipeline_layout_create_info = vk::PipelineLayoutCreateInfo::default()
            .set_layouts(std::slice::from_ref(&dsl));
            
        let pl = unsafe { self.device.create_pipeline_layout(&pipeline_layout_create_info, None) }
            .map_err(|e| format!("Не удалось создать pipeline layout: {}", e))?;
        self.pipeline_layout = Some(pl);
            
        // 4. Создаём Graphics Pipeline
        let swapchain = self.swapchain.as_ref().ok_or("Swapchain не инициализирован")?;
        
        let vert_stage = vk::PipelineShaderStageCreateInfo::default()
            .stage(vk::ShaderStageFlags::VERTEX)
            .module(vert_module)
            .name(c"main");
            
        let frag_stage = vk::PipelineShaderStageCreateInfo::default()
            .stage(vk::ShaderStageFlags::FRAGMENT)
            .module(frag_module)
            .name(c"main");
            
        let binding_desc = [vk::VertexInputBindingDescription::default()
            .binding(0)
            .stride(16)
            .input_rate(vk::VertexInputRate::VERTEX)];
        let attr_descs = [
            vk::VertexInputAttributeDescription::default()
                .binding(0).location(0).format(vk::Format::R32G32_SFLOAT).offset(0),
            vk::VertexInputAttributeDescription::default()
                .binding(0).location(1).format(vk::Format::R32G32_SFLOAT).offset(8),
        ];
        let vertex_input = vk::PipelineVertexInputStateCreateInfo::default()
            .vertex_binding_descriptions(&binding_desc)
            .vertex_attribute_descriptions(&attr_descs);
            
        let input_assembly = vk::PipelineInputAssemblyStateCreateInfo::default()
            .topology(vk::PrimitiveTopology::TRIANGLE_LIST)
            .primitive_restart_enable(false);
            
        let viewport = vk::Viewport::default()
            .x(0.0).y(0.0)
            .width(swapchain.extent.width as f32)
            .height(swapchain.extent.height as f32)
            .min_depth(0.0).max_depth(1.0);
            
        let scissor = vk::Rect2D::default()
            .offset(vk::Offset2D { x: 0, y: 0 })
            .extent(swapchain.extent);
            
        let viewport_state = vk::PipelineViewportStateCreateInfo::default()
            .viewports(std::slice::from_ref(&viewport))
            .scissors(std::slice::from_ref(&scissor));
            
        let rasterization = vk::PipelineRasterizationStateCreateInfo::default()
            .depth_clamp_enable(false)
            .rasterizer_discard_enable(false)
            .polygon_mode(vk::PolygonMode::FILL)
            .line_width(1.0)
            .cull_mode(vk::CullModeFlags::NONE)
            .front_face(vk::FrontFace::COUNTER_CLOCKWISE)
            .depth_bias_enable(false);
            
        let multisample = vk::PipelineMultisampleStateCreateInfo::default()
            .sample_shading_enable(false)
            .rasterization_samples(vk::SampleCountFlags::TYPE_1);
            
        let color_blend_attachment = vk::PipelineColorBlendAttachmentState::default()
            .color_write_mask(vk::ColorComponentFlags::RGBA)
            .blend_enable(true)
            .src_color_blend_factor(vk::BlendFactor::SRC_ALPHA)
            .dst_color_blend_factor(vk::BlendFactor::ONE_MINUS_SRC_ALPHA)
            .color_blend_op(vk::BlendOp::ADD)
            .src_alpha_blend_factor(vk::BlendFactor::ONE)
            .dst_alpha_blend_factor(vk::BlendFactor::ZERO)
            .alpha_blend_op(vk::BlendOp::ADD);
            
        let color_blending = vk::PipelineColorBlendStateCreateInfo::default()
            .logic_op_enable(false)
            .attachments(std::slice::from_ref(&color_blend_attachment));
            
        let depth_stencil = vk::PipelineDepthStencilStateCreateInfo::default()
            .depth_test_enable(false)
            .depth_write_enable(false);
            
        let stages = [vert_stage, frag_stage];
        let pipeline_create_info = vk::GraphicsPipelineCreateInfo::default()
            .stages(&stages)
            .vertex_input_state(&vertex_input)
            .input_assembly_state(&input_assembly)
            .viewport_state(&viewport_state)
            .rasterization_state(&rasterization)
            .multisample_state(&multisample)
            .depth_stencil_state(&depth_stencil)
            .color_blend_state(&color_blending)
            .layout(pl)
            .render_pass(swapchain.render_pass)
            .subpass(0);
            
        let pipelines = unsafe { 
            self.device.create_graphics_pipelines(vk::PipelineCache::null(), &[pipeline_create_info], None) 
        }.map_err(|e| format!("Не удалось создать graphics pipeline: {:?}", e))?;
        
        self.pipeline = Some(pipelines[0]);
        info!("✅ Graphics Pipeline создан");
        
        // 5. Создаём Descriptor Pool и Descriptor Set
        let pool_size = vk::DescriptorPoolSize {
            ty: vk::DescriptorType::COMBINED_IMAGE_SAMPLER,
            descriptor_count: 10,
        };
            
        let pool_create_info = vk::DescriptorPoolCreateInfo::default()
            .max_sets(10)
            .pool_sizes(std::slice::from_ref(&pool_size));
            
        let dp = unsafe { self.device.create_descriptor_pool(&pool_create_info, None) }
            .map_err(|e| format!("Не удалось создать descriptor pool: {}", e))?;
        self.descriptor_pool = Some(dp);
            
        let set_allocate_info = vk::DescriptorSetAllocateInfo::default()
            .descriptor_pool(dp)
            .set_layouts(std::slice::from_ref(&dsl));
            
        let sets = unsafe { self.device.allocate_descriptor_sets(&set_allocate_info) }
            .map_err(|e| format!("Не удалось выделить descriptor set: {}", e))?;
        self.descriptor_set = Some(sets[0]);
        info!("✅ Descriptor Set создан");
        
        // 6. Создаём Vertex Buffer
        let vertices: [f32; 24] = [
            -1.0, -1.0,  0.0, 1.0,
             1.0, -1.0,  1.0, 1.0,
            -1.0,  1.0,  0.0, 0.0,
            -1.0,  1.0,  0.0, 0.0,
             1.0, -1.0,  1.0, 1.0,
             1.0,  1.0,  1.0, 0.0,
        ];
        
        let buffer_create_info = vk::BufferCreateInfo::default()
            .size(std::mem::size_of_val(&vertices) as u64)
            .usage(vk::BufferUsageFlags::VERTEX_BUFFER)
            .sharing_mode(vk::SharingMode::EXCLUSIVE);
            
        let vb = unsafe { self.device.create_buffer(&buffer_create_info, None) }
            .map_err(|e| format!("Не удалось создать vertex buffer: {}", e))?;
        self.vertex_buffer = Some(vb);
            
        let mem_requirements = unsafe { self.device.get_buffer_memory_requirements(vb) };
        
        let mut memory_type_index = 0;
        let mem_properties = unsafe { self.instance.get_physical_device_memory_properties(self.physical_device) };
        for i in 0..mem_properties.memory_type_count {
            if (mem_requirements.memory_type_bits & (1 << i)) != 0 
                && (mem_properties.memory_types[i as usize].property_flags & vk::MemoryPropertyFlags::HOST_VISIBLE).as_raw() != 0 {
                memory_type_index = i;
                break;
            }
        }
        
        let alloc_info = vk::MemoryAllocateInfo::default()
            .allocation_size(mem_requirements.size)
            .memory_type_index(memory_type_index);
            
        let mem = unsafe { self.device.allocate_memory(&alloc_info, None) }
            .map_err(|e| format!("Не удалось выделить память для vertex buffer: {}", e))?;
        self.vertex_buffer_memory = Some(mem);
            
        unsafe { self.device.bind_buffer_memory(vb, mem, 0) }
            .map_err(|e| format!("Не удалось привязать память к vertex buffer: {}", e))?;
            
        let ptr = unsafe { self.device.map_memory(mem, 0, mem_requirements.size, vk::MemoryMapFlags::empty()) }
            .map_err(|e| format!("Не удалось замапить память: {}", e))?;
        unsafe { std::ptr::copy_nonoverlapping(vertices.as_ptr(), ptr as *mut f32, 24); }
        unsafe { self.device.unmap_memory(mem); }
        
        info!("✅ Vertex Buffer создан и заполнен");
        Ok(())
    }
    
    /// Отрисовывает quad с заданной текстурой (image_view и sampler)
    pub fn draw_texture_quad(&mut self, image_view: vk::ImageView, sampler: vk::Sampler) {
        let descriptor_set = match self.descriptor_set {
            Some(ds) => ds,
            None => return,
        };
        
        let pipeline = match self.pipeline {
            Some(p) => p,
            None => return,
        };
        
        let pipeline_layout = match self.pipeline_layout {
            Some(pl) => pl,
            None => return,
        };
        
        let vertex_buffer = match self.vertex_buffer {
            Some(vb) => vb,
            None => return,
        };
        
        // Обновляем descriptor set
        let image_info = vk::DescriptorImageInfo::default()
            .image_layout(vk::ImageLayout::SHADER_READ_ONLY_OPTIMAL)
            .image_view(image_view)
            .sampler(sampler);
            
        let write_descriptor_set = vk::WriteDescriptorSet::default()
            .dst_set(descriptor_set)
            .dst_binding(0)
            .dst_array_element(0)
            .descriptor_type(vk::DescriptorType::COMBINED_IMAGE_SAMPLER)
            .image_info(std::slice::from_ref(&image_info));
            
        unsafe {
            self.device.update_descriptor_sets(&[write_descriptor_set], &[]);
        }
        
        // Записываем команды отрисовки
        unsafe {
            self.device.cmd_bind_pipeline(self.command_buffer, vk::PipelineBindPoint::GRAPHICS, pipeline);
            self.device.cmd_bind_descriptor_sets(
                self.command_buffer,
                vk::PipelineBindPoint::GRAPHICS,
                pipeline_layout,
                0,
                &[descriptor_set],
                &[],
            );
            self.device.cmd_bind_vertex_buffers(self.command_buffer, 0, &[vertex_buffer], &[0]);
            self.device.cmd_draw(self.command_buffer, 6, 1, 0, 0);
        }
    }

    pub fn update_window_uniforms(&mut self, _uniforms: WindowUniforms) {
        // TODO
    }

    pub fn update_chrome_uniforms(&mut self, _uniforms: ChromeUniforms) {
        // TODO
    }

    

    /// Создаёт тестовую текстуру с градиентом (для проверки рендеринга)
    pub fn create_test_texture(&mut self, width: u32, height: u32) -> Result<(), String> {
        info!("🎨 Создаём тестовую текстуру {}x{}...", width, height);
        
        // Создаём VkImage
        let image_create_info = vk::ImageCreateInfo::default()
            .image_type(vk::ImageType::TYPE_2D)
            .format(vk::Format::R8G8B8A8_UNORM)
            .extent(vk::Extent3D { width, height, depth: 1 })
            .mip_levels(1)
            .array_layers(1)
            .samples(vk::SampleCountFlags::TYPE_1)
            .tiling(vk::ImageTiling::LINEAR)
            .usage(vk::ImageUsageFlags::SAMPLED | vk::ImageUsageFlags::TRANSFER_DST)
            .sharing_mode(vk::SharingMode::EXCLUSIVE)
            .initial_layout(vk::ImageLayout::PREINITIALIZED);
        
        let image = unsafe { self.device.create_image(&image_create_info, None) }
            .map_err(|e| format!("Не удалось создать image: {}", e))?;
        
        // Выделяем память
        let mem_requirements = unsafe { self.device.get_image_memory_requirements(image) };
        let mem_properties = unsafe { self.instance.get_physical_device_memory_properties(self.physical_device) };
        
        let mut memory_type_index = 0;
        for i in 0..mem_properties.memory_type_count {
            if (mem_requirements.memory_type_bits & (1 << i)) != 0 
                && (mem_properties.memory_types[i as usize].property_flags & vk::MemoryPropertyFlags::HOST_VISIBLE).as_raw() != 0 {
                memory_type_index = i;
                break;
            }
        }
        
        let alloc_info = vk::MemoryAllocateInfo::default()
            .allocation_size(mem_requirements.size)
            .memory_type_index(memory_type_index);
        
        let memory = unsafe { self.device.allocate_memory(&alloc_info, None) }
            .map_err(|e| format!("Не удалось выделить память: {}", e))?;
        
        unsafe { self.device.bind_image_memory(image, memory, 0) }
            .map_err(|e| format!("Не удалось привязать память: {}", e))?;
        
        // Маппим и заполняем градиентом
        let ptr = unsafe { self.device.map_memory(memory, 0, mem_requirements.size, vk::MemoryMapFlags::empty()) }
            .map_err(|e| format!("Не удалось замапить память: {}", e))?;
        
        let data = unsafe { std::slice::from_raw_parts_mut(ptr as *mut u8, mem_requirements.size as usize) };
        
        // Заполняем градиентом (красный → синий)
        for y in 0..height {
            for x in 0..width {
                let idx = ((y * width + x) * 4) as usize;
                if idx + 3 < data.len() {
                    let r = (x as f32 / width as f32 * 255.0) as u8;
                    let g = (y as f32 / height as f32 * 255.0) as u8;
                    let b = 128;
                    data[idx] = r;
                    data[idx + 1] = g;
                    data[idx + 2] = b;
                    data[idx + 3] = 255; // alpha
                }
            }
        }
        
        unsafe { self.device.unmap_memory(memory); }
        info!("✅ Текстура заполнена градиентом");
        
        // Создаём ImportedDmaBuf-подобную структуру для create_texture_view
        // (временно, пока нет настоящего DMA-BUF)
        let dmabuf = crate::zbridge::dmabuf_import::ImportedDmaBuf {
            fd: -1, // не настоящий fd
            width,
            height,
            format: vk::Format::R8G8B8A8_UNORM,
            image,
            memory,
            device: self.device.clone(),
        };
        
        match self.create_texture_view(dmabuf) {
            Ok(texture) => {
                self.current_texture = Some(texture);
                info!("🎨 Тестовая текстура создана и готова к рендерингу!");
            }
            Err(e) => {
                return Err(format!("Не удалось создать texture view: {}", e));
            }
        }
        
        Ok(())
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
            
                        if let Some(sm) = self.shader_module_vert { self.device.destroy_shader_module(sm, None); }
            if let Some(sm) = self.shader_module_frag { self.device.destroy_shader_module(sm, None); }
            if let Some(dsl) = self.descriptor_set_layout { self.device.destroy_descriptor_set_layout(dsl, None); }
            if let Some(pl) = self.pipeline_layout { self.device.destroy_pipeline_layout(pl, None); }
            if let Some(p) = self.pipeline { self.device.destroy_pipeline(p, None); }
            if let Some(dp) = self.descriptor_pool { self.device.destroy_descriptor_pool(dp, None); }
            if let Some(vb) = self.vertex_buffer { self.device.destroy_buffer(vb, None); }
            if let Some(mem) = self.vertex_buffer_memory { self.device.free_memory(mem, None); }

            self.device.destroy_command_pool(self.command_pool, None);
            self.device.destroy_device(None);
            self.instance.destroy_instance(None);
        }
    }
}
