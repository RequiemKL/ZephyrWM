import os

def write_file(filepath, content):
    """Полная перезапись файла"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Создан/обновлён: {filepath}")

def replace_in_file(filepath, old_str, new_str):
    """Точечная замена"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if old_str in content:
        content = content.replace(old_str, new_str)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Точечно обновлено: {filepath}")
        return True
    else:
        print(f"⚠️ Строка не найдена в {filepath}")
        return False

print("🔧 Добавляем физику, режимы движения и конфиг...\n")

# 1. Добавляем зависимость toml для конфига
os.system("cargo add toml serde --features serde/derive")

# 2. Создаём модуль config.rs
write_file('src/config.rs', '''//! # Config Module
//!
//! Загрузка настроек из ~/.config/zephyrwm/config.toml

use serde::Deserialize;
use std::path::PathBuf;

#[derive(Debug, Deserialize, Clone)]
pub struct Config {
    pub player: PlayerConfig,
    pub keybinds: KeybindsConfig,
}

#[derive(Debug, Deserialize, Clone)]
pub struct PlayerConfig {
    pub mouse_sensitivity: f32,
    pub fov: f32,
    pub move_speed: f32,
    pub jump_force: f32,
    pub gravity: f32,
}

#[derive(Debug, Deserialize, Clone)]
pub struct KeybindsConfig {
    pub toggle_immersive: String,
    pub toggle_pointer: String,
    pub toggle_flying: String,
    pub forward: String,
    pub backward: String,
    pub left: String,
    pub right: String,
    pub jump: String,
    pub crouch: String,
}

impl Config {
    pub fn load() -> Self {
        let config_path = Self::get_config_path();
        
        if config_path.exists() {
            match std::fs::read_to_string(&config_path) {
                Ok(content) => {
                    match toml::from_str(&content) {
                        Ok(config) => {
                            log::info!("📜 Конфиг загружен из {:?}", config_path);
                            return config;
                        }
                        Err(e) => {
                            log::warn!("⚠️ Ошибка парсинга конфига: {}", e);
                        }
                    }
                }
                Err(e) => {
                    log::warn!("⚠️ Не удалось прочитать конфиг: {}", e);
                }
            }
        } else {
            log::info!("📜 Конфиг не найден, создаём дефолтный...");
            Self::create_default_config(&config_path);
        }
        
        Self::default()
    }
    
    fn get_config_path() -> PathBuf {
        let mut path = dirs::config_dir().unwrap_or_else(|| PathBuf::from("."));
        path.push("zephyrwm");
        path.push("config.toml");
        path
    }
    
    fn create_default_config(path: &PathBuf) {
        let default_config = r#"[player]
mouse_sensitivity = 0.002
fov = 75.0
move_speed = 5.0
jump_force = 8.0
gravity = 9.8

[keybinds]
toggle_immersive = "F1"
toggle_pointer = "Tab"
toggle_flying = "V"
forward = "W"
backward = "S"
left = "A"
right = "D"
jump = "Space"
crouch = "LeftCtrl"
"#;
        
        if let Some(parent) = path.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let _ = std::fs::write(path, default_config);
    }
}

impl Default for Config {
    fn default() -> Self {
        Self {
            player: PlayerConfig {
                mouse_sensitivity: 0.002,
                fov: 75.0,
                move_speed: 5.0,
                jump_force: 8.0,
                gravity: 9.8,
            },
            keybinds: KeybindsConfig {
                toggle_immersive: "F1".to_string(),
                toggle_pointer: "Tab".to_string(),
                toggle_flying: "V".to_string(),
                forward: "W".to_string(),
                backward: "S".to_string(),
                left: "A".to_string(),
                right: "D".to_string(),
                jump: "Space".to_string(),
                crouch: "LeftCtrl".to_string(),
            },
        }
    }
}
''')

# 3. Добавляем dirs для получения пути к конфигу
os.system("cargo add dirs")

# 4. Обновляем player.rs — добавляем режимы и физику
write_file('src/player.rs', '''//! # Player Module
//!
//! Игрок с физикой, режимами движения и взаимодействия.

use crate::math::{Mat4, Vec3};

/// Режим взаимодействия с интерфейсом
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum InteractionMode {
    /// FPS-режим: кроссхейр, WASD + мышь для вращения
    Immersive,
    /// Курсор-режим: обычный курсор, клик по окнам
    Pointer,
}

/// Режим движения
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum MovementMode {
    /// Ходьба: гравитация, прыжок, коллизии с полом
    Walking,
    /// Полёт: нет гравитации, свободное перемещение
    Flying,
}

/// Настройки игрока (из конфига)
#[derive(Clone, Debug)]
pub struct PlayerSettings {
    pub mouse_sensitivity: f32,
    pub fov_degrees: f32,
    pub near_plane: f32,
    pub far_plane: f32,
    pub move_speed: f32,
    pub jump_force: f32,
    pub gravity: f32,
}

impl Default for PlayerSettings {
    fn default() -> Self {
        Self {
            mouse_sensitivity: 0.002,
            fov_degrees: 75.0,
            near_plane: 0.1,
            far_plane: 100.0,
            move_speed: 5.0,
            jump_force: 8.0,
            gravity: 9.8,
        }
    }
}

/// Камера игрока
#[derive(Clone, Debug)]
pub struct Camera {
    pub position: Vec3,
    pub yaw: f32,
    pub pitch: f32,
}

impl Camera {
    pub fn new() -> Self {
        Self {
            position: Vec3::new(0.0, 1.6, -2.0), // Высота глаз ~1.6м
            yaw: 0.0,
            pitch: 0.0,
        }
    }

    pub fn apply_mouse_delta(&mut self, delta_x: f32, delta_y: f32, sensitivity: f32) {
        self.yaw -= delta_x * sensitivity;
        self.pitch -= delta_y * sensitivity;
        
        const PITCH_LIMIT: f32 = std::f32::consts::FRAC_PI_2 - 0.01;
        self.pitch = self.pitch.clamp(-PITCH_LIMIT, PITCH_LIMIT);
    }

    pub fn forward(&self) -> Vec3 {
        Vec3::new(
            self.yaw.sin() * self.pitch.cos(),
            self.pitch.sin(),
            self.yaw.cos() * self.pitch.cos(),
        ).normalize()
    }

    pub fn view_matrix(&self) -> Mat4 {
        let target = self.position + self.forward();
        Mat4::look_at_lh(self.position, target, Vec3::Y)
    }
}

impl Default for Camera {
    fn default() -> Self {
        Self::new()
    }
}

/// Состояние нажатых клавиш
#[derive(Clone, Debug, Default)]
pub struct MovementInput {
    pub forward: bool,
    pub backward: bool,
    pub left: bool,
    pub right: bool,
    pub jump: bool,
    pub crouch: bool,
}

/// Игрок — центральная сущность
#[derive(Clone, Debug)]
pub struct Player {
    pub camera: Camera,
    pub settings: PlayerSettings,
    pub movement: MovementInput,
    pub interaction_mode: InteractionMode,
    pub movement_mode: MovementMode,
    pub velocity: Vec3, // Для физики
    pub is_on_ground: bool,
    pub last_frame_time: std::time::Instant,
}

impl Player {
    pub fn new() -> Self {
        Self {
            camera: Camera::new(),
            settings: PlayerSettings::default(),
            movement: MovementInput::default(),
            interaction_mode: InteractionMode::Immersive,
            movement_mode: MovementMode::Walking,
            velocity: Vec3::ZERO,
            is_on_ground: true,
            last_frame_time: std::time::Instant::now(),
        }
    }
    
    pub fn update_delta_time(&mut self) -> f32 {
        let now = std::time::Instant::now();
        let delta = now.duration_since(self.last_frame_time).as_secs_f32();
        self.last_frame_time = now;
        delta
    }
    
    /// Применяет физику и перемещение
    pub fn update_physics(&mut self, delta_time: f32) {
        let forward = self.camera.forward();
        let right = forward.cross(Vec3::Y).normalize();
        
        // Горизонтальное перемещение
        let mut horizontal_movement = Vec3::ZERO;
        
        if self.movement.forward {
            horizontal_movement = horizontal_movement + forward;
        }
        if self.movement.backward {
            horizontal_movement = horizontal_movement + forward * -1.0;
        }
        if self.movement.right {
            horizontal_movement = horizontal_movement + right;
        }
        if self.movement.left {
            horizontal_movement = horizontal_movement + right * -1.0;
        }
        
        if horizontal_movement.x != 0.0 || horizontal_movement.z != 0.0 {
            horizontal_movement = horizontal_movement.normalize();
        }
        
        let speed = self.settings.move_speed;
        self.camera.position = self.camera.position + horizontal_movement * speed * delta_time;
        
        // Вертикальная физика
        match self.movement_mode {
            MovementMode::Flying => {
                if self.movement.jump {
                    self.camera.position = self.camera.position + Vec3::Y * speed * delta_time;
                }
                if self.movement.crouch {
                    self.camera.position = self.camera.position + Vec3::Y * (-speed * delta_time);
                }
            }
            MovementMode::Walking => {
                // Гравитация
                if !self.is_on_ground {
                    self.velocity.y -= self.settings.gravity * delta_time;
                }
                
                // Прыжок
                if self.movement.jump && self.is_on_ground {
                    self.velocity.y = self.settings.jump_force;
                    self.is_on_ground = false;
                }
                
                // Применяем вертикальную скорость
                self.camera.position = self.camera.position + Vec3::Y * self.velocity.y * delta_time;
                
                // Коллизия с полом (Y = 0)
                const GROUND_LEVEL: f32 = 1.6; // Высота глаз
                if self.camera.position.y < GROUND_LEVEL {
                    self.camera.position.y = GROUND_LEVEL;
                    self.velocity.y = 0.0;
                    self.is_on_ground = true;
                }
            }
        }
    }
    
    pub fn projection_matrix(&self, aspect_ratio: f32) -> Mat4 {
        Mat4::perspective_lh(
            self.settings.fov_degrees.to_radians(),
            aspect_ratio,
            self.settings.near_plane,
            self.settings.far_plane,
        )
    }
}

impl Default for Player {
    fn default() -> Self {
        Self::new()
    }
}
''')

# 5. Обновляем app.rs — добавляем обработку режимов и физики
replace_in_file('src/app.rs',
    '''use crate::components::{Transform, WindowSurface};
use crate::player::Player;
use crate::renderer::{Renderer, WindowUniforms};''',
    '''use crate::components::{Transform, WindowSurface};
use crate::config::Config;
use crate::player::{InteractionMode, MovementMode, Player};
use crate::renderer::{Renderer, WindowUniforms};''')

# 6. Добавляем config в App
replace_in_file('src/app.rs',
    '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    test_window_entity: Option<hecs::Entity>,
}''',
    '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: Config,
    test_window_entity: Option<hecs::Entity>,
}''')

# 7. Обновляем App::new()
replace_in_file('src/app.rs',
    '''    pub fn new() -> Self {
        Self {
            window: None,
            world: World::new(),
            renderer: None,
            player: Player::new(),
            test_window_entity: None,
        }
    }''',
    '''    pub fn new() -> Self {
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
    }''')

# 8. Обновляем обработку клавиш — добавляем Tab и V
replace_in_file('src/app.rs',
    '''            // 🆕 Обработка WASD-перемещения (только в иммерсивном режиме)
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: PhysicalKey::Code(key), state, .. }, .. } => {
                if self.player.camera.is_cursor_locked {
                    let pressed = *state == ElementState::Pressed;
                    match key {
                        KeyCode::KeyW => self.player.movement.forward = pressed,
                        KeyCode::KeyS => self.player.movement.backward = pressed,
                        KeyCode::KeyA => self.player.movement.left = pressed,
                        KeyCode::KeyD => self.player.movement.right = pressed,
                        KeyCode::Space => self.player.movement.up = pressed,
                        KeyCode::ControlLeft => self.player.movement.down = pressed,
                        _ => {}
                    }
                }
            }''',
    '''            // 🆕 Обработка WASD-перемещения
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: PhysicalKey::Code(key), state, .. }, .. } => {
                let pressed = *state == ElementState::Pressed;
                
                // Переключение режимов (работает всегда)
                if pressed {
                    match key {
                        KeyCode::Tab => {
                            // Переключение Immersive <-> Pointer
                            self.player.interaction_mode = match self.player.interaction_mode {
                                InteractionMode::Immersive => {
                                    if let Some(window) = &self.window {
                                        let _ = window.set_cursor_grab(winit::window::CursorGrabMode::None);
                                        window.set_cursor_visible(true);
                                    }
                                    info!("🖱️ Режим: Pointer (обычный курсор)");
                                    InteractionMode::Pointer
                                }
                                InteractionMode::Pointer => {
                                    if let Some(window) = &self.window {
                                        let _ = window.set_cursor_grab(winit::window::CursorGrabMode::Locked);
                                        window.set_cursor_visible(false);
                                    }
                                    info!("🎯 Режим: Immersive (кроссхейр)");
                                    InteractionMode::Immersive
                                }
                            };
                        }
                        KeyCode::KeyV => {
                            // Переключение Walking <-> Flying
                            self.player.movement_mode = match self.player.movement_mode {
                                MovementMode::Walking => {
                                    info!("🕊️ Режим: Flying (полёт)");
                                    MovementMode::Flying
                                }
                                MovementMode::Flying => {
                                    info!("🚶 Режим: Walking (ходьба)");
                                    MovementMode::Walking
                                }
                            };
                        }
                        _ => {}
                    }
                }
                
                // WASD работает в обоих режимах
                match key {
                    KeyCode::KeyW => self.player.movement.forward = pressed,
                    KeyCode::KeyS => self.player.movement.backward = pressed,
                    KeyCode::KeyA => self.player.movement.left = pressed,
                    KeyCode::KeyD => self.player.movement.right = pressed,
                    KeyCode::Space => self.player.movement.jump = pressed,
                    KeyCode::ControlLeft => self.player.movement.crouch = pressed,
                    _ => {}
                }
            }''')

# 9. Обновляем F1 — теперь это устарело, используем Tab
replace_in_file('src/app.rs',
    '''            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: winit::keyboard::PhysicalKey::Code(KeyCode::F1), state: ElementState::Pressed, .. }, .. } => {
                if let Some(window) = &self.window {
                    self.player.camera.is_cursor_locked = !self.player.camera.is_cursor_locked;
                    
                    if self.player.camera.is_cursor_locked {
                        let _ = window.set_cursor_grab(CursorGrabMode::Locked);
                        window.set_cursor_visible(false);
                        info!("🔒 Курсор захвачен. F1/Escape — выход.");
                    } else {
                        let _ = window.set_cursor_grab(CursorGrabMode::None);
                        window.set_cursor_visible(true);
                        info!("🔓 Курсор освобожден.");
                    }
                }
            }''',
    '''            // F1 устарел — используем Tab для переключения режимов''')

# 10. Обновляем device_event — мышь работает только в Immersive
replace_in_file('src/app.rs',
    '''    fn device_event(&mut self, _event_loop: &ActiveEventLoop, _device_id: winit::event::DeviceId, event: DeviceEvent) {
        if let DeviceEvent::MouseMotion { delta: (delta_x, delta_y) } = event {
            if self.player.camera.is_cursor_locked {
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
    }''',
    '''    fn device_event(&mut self, _event_loop: &ActiveEventLoop, _device_id: winit::event::DeviceId, event: DeviceEvent) {
        if let DeviceEvent::MouseMotion { delta: (delta_x, delta_y) } = event {
            // Мышь работает только в Immersive режиме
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
    }''')

# 11. Обновляем RedrawRequested — добавляем физику
replace_in_file('src/app.rs',
    '''            WindowEvent::RedrawRequested => {
                if let (Some(renderer), Some(entity), Some(window)) = (&mut self.renderer, self.test_window_entity, &self.window) {
                    // 🆕 Применяем перемещение камеры (если в иммерсивном режиме)
                    if self.player.camera.is_cursor_locked {
                        let delta_time = self.player.update_delta_time();
                        self.player.movement.apply_to_camera(
                            &mut self.player.camera,
                            delta_time,
                            self.player.settings.move_speed,
                        );
                    }''',
    '''            WindowEvent::RedrawRequested => {
                if let (Some(renderer), Some(entity), Some(window)) = (&mut self.renderer, self.test_window_entity, &self.window) {
                    // 🆕 Обновляем физику каждый кадр
                    let delta_time = self.player.update_delta_time();
                    self.player.update_physics(delta_time);''')

# 12. Добавляем config в main.rs
replace_in_file('src/main.rs',
    '''mod app;
mod components;
mod renderer;
mod math;
mod player;''',
    '''mod app;
mod components;
mod renderer;
mod math;
mod player;
mod config;''')

print("\n🎉 Физика, режимы и конфиг добавлены!")
print("🎮 Tab → переключение Immersive/Pointer")
print("🕊️ V → переключение Walking/Flying")
print("🚶 WASD → перемещение (работает в обоих режимах)")
print("🦘 Space → прыжок (в Walking режиме)")
print("📜 Конфиг: ~/.config/zephyrwm/config.toml")
