import os

def write_file(filepath, content):
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Записан: {filepath}")

print("🔧 Подключаем конфиг к логике движения и убираем dead_code...\n")

# 1. Добавляем хелпер для парсинга клавиш в config.rs
with open('src/config.rs', 'r', encoding='utf-8') as f:
    config_content = f.read()

if 'pub fn parse_keycode' not in config_content:
    config_content = config_content.replace(
        'impl Default for Config {',
        '''/// Простой парсер строковых клавиш в winit::keyboard::KeyCode
pub fn parse_keycode(key_str: &str) -> Option<winit::keyboard::KeyCode> {
    use winit::keyboard::KeyCode;
    match key_str.to_uppercase().as_str() {
        "W" => Some(KeyCode::KeyW),
        "S" => Some(KeyCode::KeyS),
        "A" => Some(KeyCode::KeyA),
        "D" => Some(KeyCode::KeyD),
        "SPACE" => Some(KeyCode::Space),
        "LEFTCTRL" => Some(KeyCode::ControlLeft),
        "TAB" => Some(KeyCode::Tab),
        "V" => Some(KeyCode::KeyV),
        "F1" => Some(KeyCode::F1),
        "ESCAPE" => Some(KeyCode::Escape),
        _ => None,
    }
}

impl Default for Config {'''
    )
    write_file('src/config.rs', config_content)

# 2. Полностью переписываем app.rs для корректной работы с конфигом и физикой
write_file('src/app.rs', '''use crate::components::{Transform, WindowSurface};
use crate::config::{parse_keycode, Config};
use crate::player::{InteractionMode, MovementMode, Player};
use crate::renderer::{Renderer, WindowUniforms};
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
            
            let entity = self.world.spawn((transform.clone(), surface.clone()));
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
                let pressed = *state == ElementState::Pressed;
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

                // 🕹️ Обработка движения (работает в обоих режимах взаимодействия)
                if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                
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

                    if let Ok((transform, surface)) = self.world.query_one_mut::<(&Transform, &WindowSurface)>(entity) {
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
''')

print("\n🎉 Логика полностью подключена к конфигу!")
print("📝 Теперь все клавиши читаются из ~/.config/zephyrwm/config.toml")
print("⚙️ Физика (гравитация, прыжки) вызывается каждый кадр")
