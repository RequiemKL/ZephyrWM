//! # ZephyrWM
//! 
//! Next-generation, spatial 3D window manager and compositor.
//! Стирает границу между рабочим столом и игровым движком.
//! 
//! ## Архитектура
//! - `main.rs`: Точка входа и конфигурация логирования.
//! - `app.rs`: Управление жизненным циклом окна и событиями.
//! - `renderer.rs`: Инкапсуляция графического пайплайна `wgpu`.
//! - `components/`: ECS-компоненты (Transform, WindowSurface).
//! 
//! ## Известные upstream-варнинги
//! Некоторые предупреждения в логах при запуске являются известными issues
//! в библиотеках wgpu и драйверах NVIDIA, и не связаны с кодом ZephyrWM:
//! - `Unrecognized present mode 1000361000` — баг wgpu с NVIDIA расширениями
//! - См. https://github.com/gfx-rs/wgpu/issues/... для подробностей.

mod app;
mod components;
mod renderer;

use app::App;
use log::info;
use winit::event_loop::EventLoop;

fn main() {
    // ЧЕСТНАЯ ФИЛЬТРАЦИЯ ЛОГОВ:
    // - Наш код (zephyrwm): показываем всё от Info и выше
    // - Внешние библиотеки: показываем Warn и Error
    // Мы НЕ прячем предупреждения, а решаем их по мере возможности.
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
