use log::info;
use std::sync::Arc;
use winit::window::Window;

/// Данные для отрисовки одного окна, приходящие из ECS.
#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct WindowUniforms {
    pub position: [f32; 2], // X, Y
    pub scale: [f32; 2],    // Ширина, Высота
}

/// Графический рендерер ZephyrWM.
pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    
    // 🆕 Добавляем компоненты для отрисовки геометрии
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
}

impl Renderer {
    pub async fn new(window: Arc<Window>) -> Self {
        info!("🎨 Инициализация графического пайплайна...");
        
        let instance = wgpu::Instance::new(wgpu::InstanceDescriptor {
            backends: wgpu::Backends::VULKAN,
            ..Default::default()
        });
        
        let surface = instance.create_surface(window.clone()).unwrap();
        info!("🖼️ Surface создан (связь окно <-> GPU)");
        
        let adapter = instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            force_fallback_adapter: false,
            compatible_surface: Some(&surface),
        }).await.expect("❌ Не удалось найти GPU адаптер!");
        
        let info = adapter.get_info();
        info!("🎮 GPU: {} ({:?})", info.name, info.backend);
        
        let (device, queue) = adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("ZephyrWM Device"),
                required_features: wgpu::Features::empty(),
                required_limits: wgpu::Limits::default(),
                memory_hints: wgpu::MemoryHints::Performance,
            },
            None,
        ).await.expect("❌ Не удалось создать Device!");
        info!("⚙️ Device и Queue созданы");
        
        let surface_caps = surface.get_capabilities(&adapter);
        let surface_format = surface_caps.formats
            .iter()
            .find(|f| f.is_srgb())
            .copied()
            .unwrap_or(surface_caps.formats[0]);
        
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
        info!("✨ Surface сконфигурирован ({}x{})", size.width, size.height);

        // 🆕 1. Загружаем WGSL шейдер из файла
        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Window Shader"),
            source: wgpu::ShaderSource::Wgsl(std::borrow::Cow::Borrowed(include_str!("shaders/window.wgsl"))),
        });

        // 🆕 2. Создаем Render Pipeline
        let render_pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("Window Render Pipeline"),
            layout: None, // Автоматический layout на основе bind groups
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: "vs_main",
                buffers: &[], // У нас нет vertex buffer, мы генерируем вершины в шейдере через vertex_index!
            },
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: "fs_main",
                targets: &[Some(wgpu::ColorTargetState {
                    format: config.format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING), // Включаем прозрачность!
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                strip_index_format: None,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                polygon_mode: wgpu::PolygonMode::Fill,
                unclipped_depth: false,
                conservative: false,
            },
            depth_stencil: None,
            multisample: wgpu::MultisampleState::default(),
            multiview: None,
        });
        info!("🔧 Render Pipeline создан");

        // 🆕 3. Создаем Uniform Buffer (размер должен быть кратен 256 байтам для wgpu, но для 4x f32 = 16 байт, wgpu сам выровняет, но лучше задать явно)
        let uniform_buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("Window Uniforms Buffer"),
            size: std::mem::size_of::<WindowUniforms>() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        // 🆕 4. Создаем Bind Group (связывает буфер с шейдером)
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
        }
    }

    pub fn resize(&mut self, new_size: winit::dpi::PhysicalSize<u32>) {
        if new_size.width > 0 && new_size.height > 0 {
            self.config.width = new_size.width;
            self.config.height = new_size.height;
            self.surface.configure(&self.device, &self.config);
        }
    }

    /// 🆕 Обновляет данные окна в GPU перед отрисовкой
    pub fn update_window_uniforms(&mut self, uniforms: WindowUniforms) {
        self.queue.write_buffer(
            &self.uniform_buffer,
            0,
            bytemuck::bytes_of(&uniforms),
        );
    }

    /// Выполняет отрисовку кадра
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
            let _render_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("ZephyrWM Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        // Темно-синий с фиолетовым оттенком — цвет Zephyr 🌬️
                        load: wgpu::LoadOp::Clear(wgpu::Color {
                            r: 0.05, g: 0.05, b: 0.15, a: 1.0,
                        }),
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,
                occlusion_query_set: None,
                timestamp_writes: None,
            });

            // 🆕 5. Рисуем наше ECS-окно!
            _render_pass.set_pipeline(&self.render_pipeline);
            _render_pass.set_bind_group(0, &self.bind_group, &[]);
            _render_pass.draw(0..6, 0..1); // 6 вершин (2 треугольника = 1 квад), 1 экземпляр
        }
        
        self.queue.submit(std::iter::once(encoder.finish()));
        frame.present();
    }
}
