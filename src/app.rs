use crate::components::{Transform, WindowSurface};
use crate::renderer::{Renderer, WindowUniforms};
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::ActiveEventLoop;
use winit::window::{Window, WindowId};

pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    // Сохраняем ID нашей тестовой сущности, чтобы доставать её данные каждый кадр
    test_window_entity: Option<hecs::Entity>,
}

impl App {
    pub fn new() -> Self {
        Self {
            window: None,
            world: World::new(),
            renderer: None,
            test_window_entity: None,
        }
    }
}

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = Arc::new(
                event_loop
                    .create_window(
                        winit::window::Window::default_attributes()
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: First Geometry]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            // Создаем ECS сущность
            let transform = Transform::new(0.0, 0.0, 0.0); // Пока в 2D (центр экрана)
            let surface = WindowSurface::new(400, 300, "Тестовое окно"); // 400x300 пикселей
            
            let entity = self.world.spawn((transform.clone(), surface.clone()));
            self.test_window_entity = Some(entity);
            
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);
            info!("   📍 Позиция: {:?}", transform.position);
            info!("   📐 Размер: {}x{}", surface.width, surface.height);

            let window_clone = window.clone();
            let renderer = pollster::block_on(Renderer::new(window_clone));
            self.renderer = Some(renderer);
            self.window = Some(window);
            
            if let Some(win) = &self.window {
                win.request_redraw();
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _window_id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => {
                info!("👋 Завершение работы ZephyrWM... До встречи в Z-пространстве!");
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
                if let (Some(renderer), Some(entity)) = (&mut self.renderer, self.test_window_entity) {
                    // 🌟 БОЖЕСТВЕННЫЙ МОМЕНТ: Читаем данные из ECS и передаем в GPU!
                    if let Ok((transform, surface)) = self.world.query_one_mut::<(&Transform, &WindowSurface)>(entity) {
                        
                        // Конвертируем пиксели в нормализованные координаты (-1.0 до 1.0)
                        // Для простоты пока жестко зададим масштаб относительно окна 1280x720
                        let scale_x = (surface.width as f32) / 640.0; 
                        let scale_y = (surface.height as f32) / 360.0;
                        
                        let uniforms = WindowUniforms {
                            position: [transform.position[0], transform.position[1]],
                            scale: [scale_x, scale_y],
                        };
                        
                        renderer.update_window_uniforms(uniforms);
                    }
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
