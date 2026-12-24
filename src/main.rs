//! # ZephyrWM
//! 
//! Next-generation, spatial 3D window manager and compositor.

mod app;
mod components;
mod renderer;
mod math;
mod player;
mod chrome;
mod toolbar;  // 🆕 Кастомизируемые панели инструментов  // 🆕 Визуальная оболочка окон (рамка + glow)
mod config; // 🆕 Игрок — камера + настройки + будущая моделька

use app::App;
use log::info;
use winit::event_loop::EventLoop;

fn main() {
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
