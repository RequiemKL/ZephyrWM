//! # Glow Effect
//!
//! Неоновая подсветка вокруг окна.

/// Конфигурация glow-эффекта
#[derive(Clone, Debug)]
#[allow(dead_code)]
pub struct GlowConfig {
    /// Включён ли glow
    pub enabled: bool,
    /// Цвет свечения (RGBA)
    pub color: [f32; 4],
    /// Интенсивность (0.0 - 1.0)
    pub intensity: f32,
    /// Радиус размытия (в пикселях)
    pub radius: f32,
}

impl Default for GlowConfig {
    fn default() -> Self {
        Self {
            enabled: true,
            color: [0.5, 0.3, 0.9, 1.0], // Фиолетовый
            intensity: 0.8,
            radius: 15.0,
        }
    }
}

/// Компонент glow-эффекта (привязан к сущности окна)
#[derive(Clone, Debug)]
#[allow(dead_code)]
pub struct GlowEffect {
    pub config: GlowConfig,
}

impl GlowEffect {
    pub fn new(config: GlowConfig) -> Self {
        Self { config }
    }
}
