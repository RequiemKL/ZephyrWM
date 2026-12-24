use log::info;
use std::sync::Arc;
use winit::window::Window;

/// Данные для отрисовки окна, приходящие из ECS и Камеры.
#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarItemUniform {
    pub position: [f32; 4],                  // 16 байт
    pub size: [f32; 4],                      // 16 байт
    pub color: [f32; 4],                     // 16 байт
    pub item_type_and_shape: [f32; 4],       // 16 байт [item_type, shape, 0.0, 0.0]
} // ИТОГО: 64 байта (кратно 16)

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarUniform {
    pub position: [f32; 4],                  // 16 байт
    pub size: [f32; 4],                      // 16 байт
    pub background_color: [f32; 4],          // 16 байт
    pub visible_and_pad: [f32; 4],           // 16 байт [visible, 0.0, 0.0, 0.0]
} // ИТОГО: 64 байта (кратно 16)

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],                     // 16 байт
    pub model_scale: [f32; 4],                   // 16 байт
    pub border_thickness: f32,                   // 4 байта
    pub corner_radius: f32,                      // 4 байта
    pub glow_radius: f32,                        // 4 байта
    pub aspect_ratio: f32,                       // 4 байта (Итого блок: 16 байт)
    pub border_color: [f32; 4],                  // 16 байт
    pub header_color: [f32; 4],                  // 16 байт
    pub glow_color: [f32; 4],                    // 16 байт
    pub view: [[f32; 4]; 4],                     // 64 байта
    pub projection: [[f32; 4]; 4],               // 64 байта
    pub toolbar: ToolbarUniform,                 // 64 байта
    pub toolbar_items: [ToolbarItemUniform; 16], // 1024 байта (16 * 64)
    pub toolbar_items_count_and_pad: [f32; 4],   // 16 байт [count, 0.0, 0.0, 0.0]
} // ИТОГО: 16+16+16+16+16+16+64+64+64+1024+16 = 1312 байт. 1312 % 16 == 0. ИДЕАЛЬНО. // ИТОГО: 16+16+16+16+16+16+64+64+64+1024+16 = 1312 байт. 1312 % 16 == 0. ИДЕАЛЬНО. // Итого: 16+16+16+16+16+16+64+64+32+512+4+12 = 768 байт (кратно 16) // ИТОГО: 16+16+16+16+16+16+64+64 = 224 байта. 224 % 16 == 0. ИДЕАЛЬНО. // ИТОГО: РОВНО 208 БАЙТ. 208 % 16 == 0. ИДЕАЛЬНО. // Итого: 192 байта (идеальное выравнивание) // Итого: 16 + 16 + 4 + 12 + 16 + 64 + 64 = 192 байта // Итого: 176 байт (кратно 16)

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct WindowUniforms {
    pub model_pos: [f32; 2],      // X, Y в мировом пространстве
    pub model_scale: [f32; 2],    // Ширина, Высота в мировых единицах
    pub view: [[f32; 4]; 4],      // Матрица вида (camera)
    pub projection: [[f32; 4]; 4], // Матрица проекции (perspective)
}

pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
    pub depth_texture: wgpu::Texture,
    pub depth_texture_view: wgpu::TextureView,
    // 🆕 Chrome rendering (рамка и glow)
    pub chrome_pipeline: wgpu::RenderPipeline,
    pub chrome_uniform_buffer: wgpu::Buffer,
    pub chrome_bind_group: wgpu::BindGroup,
}

impl Renderer {
    pub async fn new(window: Arc<Window>) -> Self {
        info!("🎨 Инициализация графического пайплайна...");
        
        let instance = wgpu::Instance::new(wgpu::InstanceDescriptor {
            backends: wgpu::Backends::VULKAN,
            ..Default::default()
        });
        
        let surface = instance.create_surface(window.clone()).unwrap();
        let adapter = instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            force_fallback_adapter: false,
            compatible_surface: Some(&surface),
        }).await.expect("❌ Не удалось найти GPU адаптер!");
        
        let (device, queue) = adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("ZephyrWM Device"),
                required_features: wgpu::Features::empty(),
                required_limits: wgpu::Limits::default(),
                memory_hints: wgpu::MemoryHints::Performance,
            },
            None,
        ).await.expect("❌ Не удалось создать Device!");
        
        let surface_caps = surface.get_capabilities(&adapter);
        let surface_format = surface_caps.formats.iter().find(|f| f.is_srgb()).copied().unwrap_or(surface_caps.formats[0]);
        
        let size = window.inner_size();
        let config = wgpu::SurfaceConfiguration {
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT,
            format: surface_format,
            width: size.width.max(1),
            height: size.height.max(1),
            present_mode: wgpu::PresentMode::AutoVsync,
            alpha_mode: surface_caps.alpha_modes[0],
            view_formats: vec![],
            desired_maximum_frame_latency: 2,
        };
        surface.configure(&device, &config);

        // 🆕 Создаём Depth Texture (буфер глубины)
        let depth_texture = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("Depth Texture"),
            size: wgpu::Extent3d {
                width: config.width,
                height: config.height,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Depth32Float,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        });
        let depth_texture_view = depth_texture.create_view(&wgpu::TextureViewDescriptor::default());

        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Window Shader"),
            source: wgpu::ShaderSource::Wgsl(std::borrow::Cow::Borrowed(include_str!("shaders/window.wgsl"))),
        });

        let render_pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("Window Render Pipeline"),
            layout: None,
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: "vs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: "fs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format: config.format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None, // 🆕 Отключаем для 2D-окон (winding order инвертируется в LH проекции)
                polygon_mode: wgpu::PolygonMode::Fill,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState { // 🆕 Depth Testing!
                format: wgpu::TextureFormat::Depth32Float,
                depth_write_enabled: true,
                depth_compare: wgpu::CompareFunction::Less,
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            multiview: None,
            cache: None,
        });
        info!("🔧 Render Pipeline создан");

        // 🆕 Создаём Chrome Pipeline
        let chrome_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Chrome Shader"),
            source: wgpu::ShaderSource::Wgsl(std::borrow::Cow::Borrowed(include_str!("shaders/chrome.wgsl"))),
        });

        let chrome_pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("Chrome Render Pipeline"),
            layout: None,
            vertex: wgpu::VertexState {
                module: &chrome_shader,
                entry_point: "vs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            fragment: Some(wgpu::FragmentState {
                module: &chrome_shader,
                entry_point: "fs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format: config.format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                polygon_mode: wgpu::PolygonMode::Fill,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState { // UI рисуется поверх, не записывая глубину
                format: wgpu::TextureFormat::Depth32Float,
                depth_write_enabled: false, // Не перезаписываем Z-буфер
                depth_compare: wgpu::CompareFunction::Always, // Всегда рисуем поверх
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            multiview: None,
            cache: None,
        });
        info!("🎨 Chrome Pipeline создан");

        let chrome_uniform_buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("Chrome Uniforms Buffer"),
            size: std::mem::size_of::<ChromeUniforms>() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        let chrome_bind_group_layout = chrome_pipeline.get_bind_group_layout(0);
        let chrome_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("Chrome Bind Group"),
            layout: &chrome_bind_group_layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: chrome_uniform_buffer.as_entire_binding(),
            }],
        });

        let uniform_buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("Window Uniforms Buffer"),
            size: std::mem::size_of::<WindowUniforms>() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        let bind_group_layout = render_pipeline.get_bind_group_layout(0);
        let bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("Window Bind Group"),
            layout: &bind_group_layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: uniform_buffer.as_entire_binding(),
            }],
        });

        Self { 
            surface, 
            device, 
            queue, 
            config, 
            render_pipeline, 
            uniform_buffer, 
            bind_group,
            depth_texture,
            depth_texture_view,
            chrome_pipeline,
            chrome_uniform_buffer,
            chrome_bind_group,
        }
    }

    pub fn resize(&mut self, new_size: winit::dpi::PhysicalSize<u32>) {
        if new_size.width > 0 && new_size.height > 0 {
            self.config.width = new_size.width;
            self.config.height = new_size.height;
            self.surface.configure(&self.device, &self.config);
            
            // 🆕 Пересоздаём depth texture при изменении размера окна
            self.depth_texture = self.device.create_texture(&wgpu::TextureDescriptor {
                label: Some("Depth Texture"),
                size: wgpu::Extent3d {
                    width: new_size.width,
                    height: new_size.height,
                    depth_or_array_layers: 1,
                },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: wgpu::TextureFormat::Depth32Float,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
            });
            self.depth_texture_view = self.depth_texture.create_view(&wgpu::TextureViewDescriptor::default());
        }
    }

    pub fn update_window_uniforms(&mut self, uniforms: WindowUniforms) {
        self.queue.write_buffer(&self.uniform_buffer, 0, bytemuck::bytes_of(&uniforms));
    }

    pub fn update_chrome_uniforms(&mut self, uniforms: ChromeUniforms) {
        self.queue.write_buffer(&self.chrome_uniform_buffer, 0, bytemuck::bytes_of(&uniforms));
    }

    pub fn render(&mut self) {
        let frame = match self.surface.get_current_texture() {
            Ok(frame) => frame,
            Err(e) => {
                log::warn!("⚠️ Ошибка получения кадра: {:?}", e);
                return;
            }
        };
        
        let view = frame.texture.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("ZephyrWM Encoder"),
        });
        
        {
            let mut render_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("ZephyrWM Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Clear(wgpu::Color { r: 0.05, g: 0.05, b: 0.15, a: 1.0 }),
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment { // 🆕 Depth Attachment!
                    view: &self.depth_texture_view,
                    depth_ops: Some(wgpu::Operations {
                        load: wgpu::LoadOp::Clear(1.0), // Очищаем depth buffer значением 1.0 (максимальная глубина)
                        store: wgpu::StoreOp::Store,
                    }),
                    stencil_ops: None,
                }),
                occlusion_query_set: None,
                timestamp_writes: None,
            });

            render_pass.set_pipeline(&self.render_pipeline);
            render_pass.set_bind_group(0, &self.bind_group, &[]);
            render_pass.draw(0..6, 0..1);
        }

        // 🆕 Chrome render pass (поверх окна)
        {
            let mut chrome_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("Chrome Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Load,
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                    view: &self.depth_texture_view,
                    depth_ops: Some(wgpu::Operations {
                        load: wgpu::LoadOp::Load, // Не очищаем, проверяем глубину
                        store: wgpu::StoreOp::Store,
                    }),
                    stencil_ops: None,
                }),
                occlusion_query_set: None,
                timestamp_writes: None,
            });

            chrome_pass.set_pipeline(&self.chrome_pipeline);
            chrome_pass.set_bind_group(0, &self.chrome_bind_group, &[]);
            chrome_pass.draw(0..6, 0..1);
        }
        
        self.queue.submit(std::iter::once(encoder.finish()));
        frame.present();
    }
}
