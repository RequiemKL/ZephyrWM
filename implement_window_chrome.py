import os

print("🎨 Реализуем Window Chrome (рамка + glow + анимация)...\n")

# 1. Создаём модуль window_chrome.rs
os.makedirs('src/chrome', exist_ok=True)

with open('src/chrome/mod.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Window Chrome Module
//!
//! Визуальная оболочка окна: рамка, glow, анимации.

pub mod border;
pub mod glow;

pub use border::{WindowBorder, BorderConfig};
pub use glow::{GlowEffect, GlowConfig};
''')

with open('src/chrome/border.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Window Border
//!
//! Рамка окна с настраиваемой толщиной и анимацией.

/// Конфигурация рамки окна
#[derive(Clone, Debug)]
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
''')

with open('src/chrome/glow.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Glow Effect
//!
//! Неоновая подсветка вокруг окна.

/// Конфигурация glow-эффекта
#[derive(Clone, Debug)]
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
pub struct GlowEffect {
    pub config: GlowConfig,
}

impl GlowEffect {
    pub fn new(config: GlowConfig) -> Self {
        Self { config }
    }
}
''')

# 2. Обновляем components/mod.rs
with open('src/components/mod.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'pub mod chrome;' not in content:
    content = content.rstrip() + '\npub mod chrome;\n'
    with open('src/components/mod.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен модуль chrome в components/mod.rs")

# 3. Создаём шейдер для chrome (SDF-based)
with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write('''// Chrome Shader — рамка + glow с использованием SDF
struct ChromeUniforms {
    window_pos: vec2<f32>,      // Позиция окна (NDC)
    window_size: vec2<f32>,     // Размер окна (NDC)
    border_thickness: f32,      // Толщина рамки
    border_color: vec4<f32>,    // Цвет рамки
    corner_radius: f32,         // Скругление углов
    glow_color: vec4<f32>,      // Цвет glow
    glow_intensity: f32,        // Интенсивность glow
    glow_radius: f32,           // Радиус glow
    time: f32,                  // Время для анимации
}

@group(0) @binding(0)
var<uniform> uniforms: ChromeUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    // Генерируем квад, покрывающий окно + glow
    let padding = uniforms.glow_radius;
    let pos = array<vec2<f32>, 6>(
        vec2<f32>(-1.0, -1.0),
        vec2<f32>( 1.0, -1.0),
        vec2<f32>( 1.0,  1.0),
        vec2<f32>(-1.0, -1.0),
        vec2<f32>( 1.0,  1.0),
        vec2<f32>(-1.0,  1.0),
    );
    
    // Масштабируем и позиционируем
    let size_with_glow = uniforms.window_size + vec2<f32>(padding * 2.0);
    let center = uniforms.window_pos + uniforms.window_size * 0.5;
    let world_pos = pos[vertex_index] * size_with_glow * 0.5 + center;
    
    var out: VertexOutput;
    out.position = vec4<f32>(world_pos, 0.0, 1.0);
    
    // UV координаты (0..1) для SDF
    out.uv = pos[vertex_index] * 0.5 + 0.5;
    
    return out;
}

// SDF для скруглённого прямоугольника
fn rounded_rect_sdf(p: vec2<f32>, size: vec2<f32>, radius: f32) -> f32 {
    let q = abs(p) - size * 0.5 + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2<f32>(0.0))) - radius;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    // Преобразуем UV в локальные координаты окна
    let local_pos = (in.uv - 0.5) * uniforms.window_size;
    let half_size = uniforms.window_size * 0.5;
    
    // SDF для окна
    let window_dist = rounded_rect_sdf(local_pos, uniforms.window_size, uniforms.corner_radius);
    
    // SDF для внутренней области (без рамки)
    let inner_size = uniforms.window_size - vec2<f32>(uniforms.border_thickness * 2.0);
    let inner_dist = rounded_rect_sdf(local_pos, inner_size, max(0.0, uniforms.corner_radius - uniforms.border_thickness));
    
    // Рамка: область между outer и inner SDF
    let border_mask = smoothstep(0.0, 1.0, -window_dist) - smoothstep(0.0, 1.0, -inner_dist);
    
    // Glow: размытие за пределами окна
    let glow_mask = smoothstep(uniforms.glow_radius, 0.0, window_dist);
    
    // Анимация пульсации (синусоида)
    let pulse = 0.8 + 0.2 * sin(uniforms.time * 3.14159);
    
    // Финальный цвет
    var color = vec4<f32>(0.0);
    
    // Рамка
    color += uniforms.border_color * border_mask * pulse;
    
    // Glow
    color += uniforms.glow_color * glow_mask * uniforms.glow_intensity;
    
    // Alpha blending
    color.a = max(border_mask, glow_mask * uniforms.glow_intensity);
    
    return color;
}
''')

print("✅ Создан модуль chrome и шейдер")
print("🎨 Следующий шаг: интегрировать chrome в renderer")
