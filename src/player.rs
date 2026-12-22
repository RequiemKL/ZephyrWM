//! # Player Module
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
    pub jump: bool,      // Space в Walking
    pub crouch: bool,    // LeftCtrl в Walking
    pub fly_up: bool,    // Space в Flying
    pub fly_down: bool,  // LeftShift в Flying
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
        // В режиме Walking движение должно быть строго по горизонтали (XZ плоскость)
        let mut forward = self.camera.forward();
        if self.movement_mode == MovementMode::Walking {
            forward.y = 0.0;
        }
        let forward = if forward.x != 0.0 || forward.z != 0.0 {
            forward.normalize()
        } else {
            forward
        };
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
