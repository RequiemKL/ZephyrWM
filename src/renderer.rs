use log::info;
use std::sync::Arc;
use winit::window::Window;

/// Графический рендерер ZephyrWM.
/// 
/// Инкапсулирует всю логику взаимодействия с GPU через `wgpu`.
/// Отвечает за создание поверхности, запрос устройства и отрисовку кадров.
pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
}

impl Renderer {
    /// Асинхронно инициализирует графический пайплайн для заданного окна.
    /// 
    /// Мы явно указываем использование только Vulkan бэкенда,
    /// чтобы избежать лишних варнингов от GLES под Wayland.
    pub async fn new(window: Arc<Window>) -> Self {
        info!("🎨 Инициализация графического пайплайна...");
        
        // ЯВНО указываем только Vulkan — это убирает варнинг про GLES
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
        
        Self { surface, device, queue, config }
    }

    pub fn resize(&mut self, new_size: winit::dpi::PhysicalSize<u32>) {
        if new_size.width > 0 && new_size.height > 0 {
            self.config.width = new_size.width;
            self.config.height = new_size.height;
            self.surface.configure(&self.device, &self.config);
        }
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
            let _render_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("ZephyrWM Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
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
        }
        
        self.queue.submit(std::iter::once(encoder.finish()));
        frame.present();
    }
}
