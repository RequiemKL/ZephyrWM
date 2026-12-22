mod components;

use components::{Transform, WindowSurface};
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::{ActiveEventLoop, EventLoop};
use winit::window::{Window, WindowId};

struct App {
    window: Option<Arc<Window>>,
    world: World,
    surface: Option<wgpu::Surface<'static>>,
    device: Option<wgpu::Device>,
    queue: Option<wgpu::Queue>,
    config: Option<wgpu::SurfaceConfiguration>,
}

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = Arc::new(
                event_loop
                    .create_window(
                        winit::window::Window::default_attributes()
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: Clean Exit]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            let transform = Transform::new(0.0, 1.5, -2.0);
            let surface = WindowSurface::new(960, 540, "Тестовое окно");
            
            let entity = self.world.spawn((transform.clone(), surface.clone()));
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);
            info!("   📍 Позиция: {:?}", transform.position);
            info!("   📐 Размер: {}x{}", surface.width, surface.height);
            info!("   🏷️ Заголовок: {}", surface.title);

            let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::default());
            let surface_wgpu = instance.create_surface(window.clone()).unwrap();
            
            let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
                power_preference: wgpu::PowerPreference::HighPerformance,
                force_fallback_adapter: false,
                compatible_surface: Some(&surface_wgpu),
            })).expect("❌ Не удалось найти GPU адаптер!");
            
            let (device, queue) = pollster::block_on(adapter.request_device(
                &wgpu::DeviceDescriptor {
                    label: Some("ZephyrWM Device"),
                    required_features: wgpu::Features::empty(),
                    required_limits: wgpu::Limits::default(),
                    memory_hints: wgpu::MemoryHints::Performance,
                },
                None,
            )).expect("❌ Не удалось создать Device!");
            
            let surface_caps = surface_wgpu.get_capabilities(&adapter);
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
            surface_wgpu.configure(&device, &config);
            
            window.request_redraw();
            
            self.window = Some(window);
            self.surface = Some(surface_wgpu);
            self.device = Some(device);
            self.queue = Some(queue);
            self.config = Some(config);
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _window_id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => {
                info!("👋 Завершение работы ZephyrWM... До встречи в Z-пространстве!");
                
                // 🔥 КРИТИЧЕСКИ ВАЖНО: Очищаем ресурсы wgpu ДО закрытия окна, 
                // иначе будет Segmentation Fault при уничтожении Arc<Window>
                self.surface = None;
                self.device = None;
                self.queue = None;
                self.config = None;
                
                event_loop.exit();
            }
            WindowEvent::Resized(new_size) => {
                if let Some(config) = &mut self.config {
                    if new_size.width > 0 && new_size.height > 0 {
                        config.width = new_size.width;
                        config.height = new_size.height;
                        if let (Some(surface), Some(device)) = (&self.surface, &self.device) {
                            surface.configure(device, config);
                        }
                    }
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            WindowEvent::RedrawRequested => {
                if let (Some(surface), Some(device), Some(queue), Some(_config)) = 
                    (&self.surface, &self.device, &self.queue, &self.config) {
                    
                    let frame = match surface.get_current_texture() {
                        Ok(frame) => frame,
                        Err(e) => {
                            log::warn!("⚠️ Ошибка получения кадра: {:?}", e);
                            return;
                        }
                    };
                    
                    let view = frame.texture.create_view(&wgpu::TextureViewDescriptor::default());
                    let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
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
                    
                    queue.submit(std::iter::once(encoder.finish()));
                    frame.present();
                }
                
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            _ => {}
        }
    }
}

fn main() {
    // 🔥 ФИЛЬТРАЦИЯ ЛОГОВ: Отключаем спам от загрузчика Vulkan
    env_logger::builder()
        .filter_level(log::LevelFilter::Info)
        .filter_module("wgpu_hal::vulkan::instance", log::LevelFilter::Error) // Тихо для instance
        .filter_module("wgpu_hal", log::LevelFilter::Warn) // Только предупреждения и ошибки для hal
        .init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");
    info!("🚀 Добро пожаловать в третье измерение (ось Z).");

    let event_loop = EventLoop::new().unwrap();
    let mut app = App {
        window: None,
        world: World::new(),
        surface: None,
        device: None,
        queue: None,
        config: None,
    };
    
    event_loop.run_app(&mut app).unwrap();
}
