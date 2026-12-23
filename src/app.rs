use crate::chrome::{BorderConfig, GlowConfig, WindowBorder, GlowEffect};
use crate::components::{Transform, WindowSurface};
use crate::config::{parse_keycode, Config};
use crate::player::{InteractionMode, MovementMode, Player};
use crate::renderer::{ChromeUniforms, Renderer, WindowUniforms};
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::{DeviceEvent, ElementState, KeyEvent, WindowEvent};
use winit::event_loop::ActiveEventLoop;
use winit::keyboard::{KeyCode, PhysicalKey};
use winit::window::{CursorGrabMode, Window, WindowId};

pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: Config,
    test_window_entity: Option<hecs::Entity>,
}

impl App {
    pub fn new() -> Self {
        let config = Config::load();
        let mut player = Player::new();
        
        // Применяем настройки из конфига
        player.settings.mouse_sensitivity = config.player.mouse_sensitivity;
        player.settings.fov_degrees = config.player.fov;
        player.settings.move_speed = config.player.move_speed;
        player.settings.jump_force = config.player.jump_force;
        player.settings.gravity = config.player.gravity;
        
        log::info!("🚶 Стартовый режим: Walking (строгая ходьба по полу, Space для прыжка)");
        log::info!("🎮 Нажми 'V' для полёта, 'Tab' для обычного курсора");
        
        Self {
            window: None,
            world: World::new(),
            renderer: None,
            player,
            config,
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
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: Config Driven]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            let transform = Transform::new(0.0, 0.0, 0.0);
            let surface = WindowSurface::new(1, 1, "Тестовое 3D окно");
            
            // 🆕 Добавляем chrome компоненты
            let border = WindowBorder::new(BorderConfig {
                thickness: 0.05,
                color: [0.4, 0.4, 0.9, 1.0], // Синяя рамка
                corner_radius: 0.1,
                animated: true,
                animation_speed: 2.0,
            });
            
            let glow = GlowEffect::new(GlowConfig {
                enabled: true,
                color: [0.6, 0.3, 0.9, 1.0], // Фиолетовый glow
                intensity: 0.8,
                radius: 0.2,
            });
            
            let entity = self.world.spawn((transform.clone(), surface.clone(), border, glow));
            self.test_window_entity = Some(entity);
            
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);

            let window_clone = window.clone();
            let renderer = pollster::block_on(Renderer::new(window_clone));
            self.renderer = Some(renderer);
            self.window = Some(window);
            
            if let Some(win) = &self.window {
                win.request_redraw();
            }
        }
    }

    fn device_event(&mut self, _event_loop: &ActiveEventLoop, _device_id: winit::event::DeviceId, event: DeviceEvent) {
        if let DeviceEvent::MouseMotion { delta: (delta_x, delta_y) } = event {
            if self.player.interaction_mode == InteractionMode::Immersive {
                self.player.camera.apply_mouse_delta(
                    delta_x as f32, 
                    delta_y as f32, 
                    self.player.settings.mouse_sensitivity,
                );
                if let Some(win) = &self.window {
                    win.request_redraw();
                }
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
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: PhysicalKey::Code(key), state, .. }, .. } => {
                let pressed = state == ElementState::Pressed;
                let kb = &self.config.keybinds;

                // 🎮 Обработка переключения режимов (только при нажатии)
                if pressed {
                    if parse_keycode(&kb.toggle_pointer) == Some(key) {
                        self.player.interaction_mode = match self.player.interaction_mode {
                            InteractionMode::Immersive => {
                                if let Some(window) = &self.window {
                                    let _ = window.set_cursor_grab(CursorGrabMode::None);
                                    window.set_cursor_visible(true);
                                }
                                info!("🖱️ Режим: Pointer (обычный курсор)");
                                InteractionMode::Pointer
                            }
                            InteractionMode::Pointer => {
                                if let Some(window) = &self.window {
                                    let _ = window.set_cursor_grab(CursorGrabMode::Locked);
                                    window.set_cursor_visible(false);
                                }
                                info!("🎯 Режим: Immersive (кроссхейр)");
                                InteractionMode::Immersive
                            }
                        };
                    }

                    if parse_keycode(&kb.toggle_flying) == Some(key) {
                        self.player.movement_mode = match self.player.movement_mode {
                            MovementMode::Walking => {
                                info!("🕊️ Режим: Flying (полёт)");
                                MovementMode::Flying
                            }
                            MovementMode::Flying => {
                                info!("🚶 Режим: Walking (ходьба с гравитацией)");
                                MovementMode::Walking
                            }
                        };
                    }
                }

                // 🕹️ Обработка движения (зависит от настройки allow_movement_in_pointer)
                let can_move = self.player.interaction_mode == InteractionMode::Immersive 
                            || self.config.player.allow_movement_in_pointer;

                if can_move {
                    if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                    if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                    if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                    if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                    
                    // Разделяем управление для Walking и Flying
                    if self.player.movement_mode == MovementMode::Flying {
                        if parse_keycode(&kb.fly_up) == Some(key) { self.player.movement.fly_up = pressed; }
                        if parse_keycode(&kb.fly_down) == Some(key) { self.player.movement.fly_down = pressed; }
                    } else {
                        if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                        if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                    }
                }
                
                // Escape для выхода, если не в иммерсивном режиме (или если это забинжено)
                if pressed && key == KeyCode::Escape && self.player.interaction_mode == InteractionMode::Pointer {
                    event_loop.exit();
                }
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
                if let (Some(renderer), Some(entity), Some(window)) = (&mut self.renderer, self.test_window_entity, &self.window) {
                    // ⚙️ Обновляем физику и перемещение каждый кадр
                    let delta_time = self.player.update_delta_time();
                    self.player.update_physics(delta_time);

                    if let Ok((transform, surface, border, _glow)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect)>(entity) {
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        let projection = self.player.projection_matrix(aspect);
                        
                        let uniforms = WindowUniforms {
                            model_pos: [transform.position[0], transform.position[1]],
                            model_scale: [surface.width as f32, surface.height as f32],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };
                        renderer.update_window_uniforms(uniforms);
                        
                        // 🆕 Обновляем chrome uniforms
                        border.update(delta_time);
                        
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        
                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.008,     // Очень тонкая, элегантная рамка
                            corner_radius: 0.06,         // Мягкие скругления
                            glow_radius: 0.04,           // Компактное свечение
                            aspect_ratio: aspect,        
                            border_color: [0.5, 0.6, 0.9, 1.0],  // Светлый неон
                            header_color: [0.1, 0.1, 0.15, 0.9], // Глубокий темный цвет для шапки
                            glow_color: [0.4, 0.5, 1.0, 1.0],    
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };
                        renderer.update_chrome_uniforms(chrome_uniforms);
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
