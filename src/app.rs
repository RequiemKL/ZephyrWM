use crate::components::{Transform, WindowSurface};
use crate::renderer::Renderer;
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::ActiveEventLoop;
use winit::window::{Window, WindowId};

/// Главное состояние приложения ZephyrWM.
/// 
/// Управляет жизненным циклом окна, миром ECS и делегирует 
/// задачи отрисовки модулю `Renderer`.
pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
}

impl App {
    /// Создает новый экземпляр приложения с пустым миром ECS.
    pub fn new() -> Self {
        Self {
            window: None,
            world: World::new(),
            renderer: None,
        }
    }
}

impl ApplicationHandler for App {
    /// Вызывается, когда система готова отрисовывать окно (или после его воссоздания).
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = Arc::new(
                event_loop
                    .create_window(
                        winit::window::Window::default_attributes()
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: Docs & Clean]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            // Создаем первую тестовую сущность в ECS
            let transform = Transform::new(0.0, 1.5, -2.0);
            let surface = WindowSurface::new(960, 540, "Тестовое окно");
            let entity = self.world.spawn((transform.clone(), surface.clone()));
            
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);
            info!("   📍 Позиция: {:?}", transform.position);
            info!("   📐 Размер: {}x{}", surface.width, surface.height);
            info!("   🏷️ Заголовок: {}", surface.title);

            // Инициализируем рендерер асинхронно
            let window_clone = window.clone();
            let renderer = pollster::block_on(Renderer::new(window_clone));
            self.renderer = Some(renderer);
            self.window = Some(window);
            
            if let Some(win) = &self.window {
                win.request_redraw();
            }
        }
    }

    /// Обрабатывает события, поступающие от оконного менеджера ОС.
    fn window_event(&mut self, event_loop: &ActiveEventLoop, _window_id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => {
                info!("👋 Завершение работы ZephyrWM... До встречи в Z-пространстве!");
                // Очищаем рендерер ПЕРЕД закрытием окна, чтобы избежать segfault
                self.renderer = None;
                event_loop.exit();
            }
            WindowEvent::Resized(new_size) => {
                if let Some(renderer) = &mut self.renderer {
                    renderer.resize(new_size);
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            WindowEvent::RedrawRequested => {
                if let Some(renderer) = &mut self.renderer {
                    renderer.render();
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            _ => {}
        }
    }
}
