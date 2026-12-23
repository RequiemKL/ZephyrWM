//! # Window Border
//!
//! Рамка окна с настраиваемой толщиной и анимацией.

/// Конфигурация рамки окна
#[derive(Clone, Debug)]
#[allow(dead_code)]
pub struct BorderConfig {
    /// Толщина рамки в пикселях
    pub thickness: f32,
    /// Цвет рамки (RGBA)
    pub color: [f32; 4],
    /// Скругление углов (0 = острые углы)
    pub corner_radius: f32,
    /// Анимация включена
    pub animated: bool,
    /// Скорость анимации (если включена)
    pub animation_speed: f32,
}

impl Default for BorderConfig {
    fn default() -> Self {
        Self {
            thickness: 2.0,
            color: [0.4, 0.4, 0.6, 1.0], // Серо-голубой
            corner_radius: 8.0,
            animated: true,
            animation_speed: 1.0,
        }
    }
}

/// Компонент рамки окна (привязан к сущности окна)
#[derive(Clone, Debug)]
pub struct WindowBorder {
    pub config: BorderConfig,
    /// Текущее время для анимации
    pub time: f32,
}

impl WindowBorder {
    pub fn new(config: BorderConfig) -> Self {
        Self {
            config,
            time: 0.0,
        }
    }
    
    /// Обновляет анимацию (вызывается каждый кадр)
    pub fn update(&mut self, delta_time: f32) {
        if self.config.animated {
            self.time += delta_time * self.config.animation_speed;
        }
    }
}
