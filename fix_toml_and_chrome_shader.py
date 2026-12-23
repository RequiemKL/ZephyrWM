import os

print("🔧 Исправляем дубликат в конфиге и динамическую индексацию в шейдере...\n")

# 1. Чистим конфиг от дубликатов
config_path = os.path.expanduser("~/.config/zephyrwm/config.toml")
if os.path.exists(config_path):
    with open(config_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Удаляем дублирующиеся строки, сохраняя порядок
    seen = set()
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith('#'):
            key = stripped.split('=')[0].strip()
            if key in seen:
                continue # Пропускаем дубликат
            seen.add(key)
        cleaned_lines.append(line)
    
    with open(config_path, 'w', encoding='utf-8') as f:
        f.writelines(cleaned_lines)
    print("✅ Конфиг очищен от дубликатов ключей")

# 2. Исправляем chrome.wgsl, заменяя массив на switch (как в window.wgsl)
chrome_shader = '''// Chrome Shader — рамка + glow с использованием SDF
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
    // 🆕 ИСПОЛЬЗУЕМ SWITCH ВМЕСТО ДИНАМИЧЕСКОЙ ИНДЕКСАЦИИ МАССИВА
    var out_pos: vec2<f32>;
    switch (vertex_index) {
        case 0u: { out_pos = vec2<f32>(-1.0, -1.0); }
        case 1u: { out_pos = vec2<f32>( 1.0, -1.0); }
        case 2u: { out_pos = vec2<f32>( 1.0,  1.0); }
        case 3u: { out_pos = vec2<f32>(-1.0, -1.0); }
        case 4u: { out_pos = vec2<f32>( 1.0,  1.0); }
        case 5u: { out_pos = vec2<f32>(-1.0,  1.0); }
        default: { out_pos = vec2<f32>(0.0, 0.0); }
    }
    
    // Масштабируем и позиционируем с учетом glow
    let padding = uniforms.glow_radius;
    let size_with_glow = uniforms.window_size + vec2<f32>(padding * 2.0);
    let center = uniforms.window_pos + uniforms.window_size * 0.5;
    let world_pos = out_pos * size_with_glow * 0.5 + center;
    
    var out: VertexOutput;
    out.position = vec4<f32>(world_pos, 0.0, 1.0);
    
    // UV координаты (0..1) для SDF
    out.uv = out_pos * 0.5 + 0.5;
    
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
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(chrome_shader)

print("✅ Шейдер chrome.wgsl исправлен (используется switch вместо динамической индексации)")
print("\n🎉 Теперь можно запускать!")
