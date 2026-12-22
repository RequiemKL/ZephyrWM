use hecs::World;
use log::info;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::{ActiveEventLoop, EventLoop};
use winit::window::{Window, WindowId};

struct App {
    window: Option<Window>,
    world: World,
    // Пока просто храним информацию о GPU, позже здесь будет Surface и Device
    gpu_info: Option<String>,
}

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = event_loop
                .create_window(
                    winit::window::Window::default_attributes()
                        .with_title("ZephyrWM 🌬️ [Pre-Alpha: GPU Init]")
                        .with_inner_size(winit::dpi::LogicalSize::new(800, 600)),
                )
                .unwrap();
            
            info!("🪟 Окно ZephyrWM успешно создано!");
            self.window = Some(window);
            
            let entity = self.world.spawn(());
            info!("📦 Сущность создана в ECS мире с ID: {:?}", entity);

            // 🎨 МАГИЯ WGPU: Инициализируем графический API
            info!("🔍 Запрос информации о GPU...");
            let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::default());
            
            // Используем pollster для блокирующего вызова асинхронного кода wgpu
            let adapter_opt = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
                power_preference: wgpu::PowerPreference::HighPerformance,
                force_fallback_adapter: false,
                compatible_surface: None,
            }));

            match adapter_opt {
                Some(adapter) => {
                    let info = adapter.get_info();
                    self.gpu_info = Some(format!("{} ({:?})", info.name, info.backend));
                    info!("🎮 GPU успешно обнаружен: {}", self.gpu_info.as_ref().unwrap());
                    info!("✨ ZephyrWM готов к рендерингу 3D-сцен!");
                }
                None => {
                    log::error!("❌ Не удалось найти подходящий GPU адаптер!");
                }
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _window_id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => {
                info!("👋 Завершение работы ZephyrWM... До встречи в Z-пространстве!");
                event_loop.exit();
            }
            _ => {}
        }
    }
}

fn main() {
    env_logger::builder()
        .filter_level(log::LevelFilter::Info)
        .init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");
    info!("🚀 Добро пожаловать в третье измерение (ось Z).");

    let event_loop = EventLoop::new().unwrap();
    let mut app = App {
        window: None,
        world: World::new(),
        gpu_info: None,
    };
    
    event_loop.run_app(&mut app).unwrap();
}
