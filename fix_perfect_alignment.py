print("🔧 Применяем идеальное 16-байтное выравнивание (без скрытых отступов)...\n")

# 1. Идеальная Rust структура (ровно 96 байт)
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub window_pos: [f32; 4],        // 16 байт (x, y, 0, 0)
    pub window_size: [f32; 4],       // 16 байт (x, y, 0, 0)
    pub border_thickness: f32,       // 4 байта
    pub corner_radius: f32,          // 4 байта
    pub glow_intensity: f32,         // 4 байта
    pub time: f32,                   // 4 байта (итого 16 байт для этого блока)
    pub border_color: [f32; 4],      // 16 байт
    pub glow_color: [f32; 4],        // 16 байт
    pub glow_radius: f32,            // 4 байта
    pub _pad1: f32,                  // 4 байта
    pub _pad2: f32,                  // 4 байта
    pub _pad3: f32,                  // 4 байта (итого 16 байт для этого блока)
}'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим и заменяем старую структуру на новую
import re
# Используем regex для надежного поиска структуры между #[repr(C)] и }
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура ChromeUniforms идеально выровнена (96 байт)")
else:
    print("⚠️ Не удалось найти структуру через regex, проверьте вручную")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Идеальная WGSL структура (зеркально Rust, ровно 96 байт)
wgsl_shader = '''// Chrome Shader — рамка + glow с использованием SDF
struct ChromeUniforms {
    window_pos: vec4<f32>,
    window_size: vec4<f32>,
    border_thickness: f32,
    corner_radius: f32,
    glow_intensity: f32,
    time: f32,
    border_color: vec4<f32>,
    glow_color: vec4<f32>,
    glow_radius: f32,
    _pad1: f32,
    _pad2: f32,
    _pad3: f32,
}

@group(0) @binding(0)
var<uniform> uniforms: ChromeUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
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
    
    let padding = uniforms.glow_radius;
    let size_with_glow = vec2<f32>(uniforms.window_size.x, uniforms.window_size.y) + vec2<f32>(padding * 2.0);
    let center = vec2<f32>(uniforms.window_pos.x, uniforms.window_pos.y) + vec2<f32>(uniforms.window_size.x, uniforms.window_size.y) * 0.5;
    let world_pos = out_pos * size_with_glow * 0.5 + center;
    
    var out: VertexOutput;
    out.position = vec4<f32>(world_pos, 0.0, 1.0);
    out.uv = out_pos * 0.5 + 0.5;
    
    return out;
}

fn rounded_rect_sdf(p: vec2<f32>, size: vec2<f32>, radius: f32) -> f32 {
    let q = abs(p) - size * 0.5 + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2<f32>(0.0))) - radius;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    let local_pos = (in.uv - 0.5) * vec2<f32>(uniforms.window_size.x, uniforms.window_size.y);
    let win_size = vec2<f32>(uniforms.window_size.x, uniforms.window_size.y);
    let window_dist = rounded_rect_sdf(local_pos, win_size, uniforms.corner_radius);
    
    let inner_size = win_size - vec2<f32>(uniforms.border_thickness * 2.0);
    let inner_dist = rounded_rect_sdf(local_pos, inner_size, max(0.0, uniforms.corner_radius - uniforms.border_thickness));
    
    let border_mask = smoothstep(0.0, 1.0, -window_dist) - smoothstep(0.0, 1.0, -inner_dist);
    let glow_mask = smoothstep(uniforms.glow_radius, 0.0, window_dist);
    let pulse = 0.8 + 0.2 * sin(uniforms.time * 3.14159);
    
    var color = vec4<f32>(0.0);
    color += uniforms.border_color * border_mask * pulse;
    color += uniforms.glow_color * glow_mask * uniforms.glow_intensity;
    color.a = max(border_mask, glow_mask * uniforms.glow_intensity);
    
    return color;
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ WGSL структура ChromeUniforms идеально выровнена (зеркально Rust)")

# 3. Обновляем инициализацию в app.rs
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            window_pos: [transform.position[0], transform.position[1]],
                            window_size: [surface.width as f32, surface.height as f32],
                            _pad1: [0.0; 2],
                            border_thickness: border.config.thickness,
                            _pad2: [0.0; 3],
                            border_color: border.config.color,
                            corner_radius: border.config.corner_radius,
                            _pad3: [0.0; 3],
                            glow_color: glow.config.color,
                            glow_intensity: glow.config.intensity,
                            glow_radius: glow.config.radius,
                            time: border.time,
                            _pad4: [0.0; 3],
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            window_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            window_size: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: border.config.thickness,
                            corner_radius: border.config.corner_radius,
                            glow_intensity: glow.config.intensity,
                            time: border.time,
                            border_color: border.config.color,
                            glow_color: glow.config.color,
                            glow_radius: glow.config.radius,
                            _pad1: 0.0,
                            _pad2: 0.0,
                            _pad3: 0.0,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация ChromeUniforms в app.rs обновлена под новую структуру")
else:
    print("⚠️ Блок инициализации не найден, возможно, он уже обновлен или имеет другой формат.")

print("\n🎉 Идеальное выравнивание применено! Размер буфера теперь ровно 96 байт везде.")
