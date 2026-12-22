mod app;
mod components;
mod renderer;

use app::App;
use log::info;
use winit::event_loop::EventLoop;

fn main() {
    // 🔥 БОЖЕСТВЕННАЯ ФИЛЬТРАЦИЯ ЛОГОВ:
    // По умолчанию показываем только Warn и Error для всех внешних библиотек (wgpu, winit и т.д.)
    // Но разрешаем Info для нашего собственного кода (zephyrwm)
    env_logger::builder()
        .filter_level(log::LevelFilter::Warn)
        .filter_module("zephyrwm", log::LevelFilter::Info)
        .init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");
    info!("🚀 Добро пожаловать в третье измерение (ось Z).");

    let event_loop = EventLoop::new().unwrap();
    let mut app = App::new();
    
    event_loop.run_app(&mut app).unwrap();
}
