print("🎨 ПРЕВРАЩАЕМ MS-DOS В ПРЕМИАЛЬНЫЙ FUTURISTIC UI...\n")

# 1. ИДЕАЛЬНАЯ СТРУКТУРА (224 байта, кратно 16, ноль паддинга, ноль догадок)
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],             // 16 байт
    pub model_scale: [f32; 4],           // 16 байт
    pub border_thickness: f32,           // 4 байта
    pub corner_radius: f32,              // 4 байта
    pub glow_radius: f32,                // 4 байта
    pub aspect_ratio: f32,               // 4 байта (КРИТИЧНО для идеальных кругов/скруглений)
    pub border_color: [f32; 4],          // 16 байт
    pub header_color: [f32; 4],          // 16 байт
    pub glow_color: [f32; 4],            // 16 байт
    pub view: [[f32; 4]; 4],             // 64 байта
    pub projection: [[f32; 4]; 4],       // 64 байта
} // ИТОГО: 16+16+16+16+16+16+64+64 = 224 байта. 224 % 16 == 0. ИДЕАЛЬНО.'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура обновлена (224 байта, идеальное выравнивание)")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. ПРЕМИАЛЬНЫЙ SDF ШЕЙДЕР (Сглаживание, Glow, Скругления)
wgsl_shader = '''// Premium Chrome Shader: SDF-based rounded corners, smooth glow, and modern UI
struct ChromeUniforms {
    model_pos: vec4<f32>,
    model_scale: vec4<f32>,
    border_thickness: f32,
    corner_radius: f32,
    glow_radius: f32,
    aspect_ratio: f32,
    border_color: vec4<f32>,
    header_color: vec4<f32>,
    glow_color: vec4<f32>,
    view: mat4x4<f32>,
    projection: mat4x4<f32>,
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
    
    // Рисуем ПОВЕРХ окна (Z = +0.001)
    let local_pos = vec4<f32>(out_pos.x * uniforms.model_scale.x, out_pos.y * uniforms.model_scale.y, 0.001, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    let clip_pos = uniforms.projection * uniforms.view * world_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    out.uv = out_pos * 0.5 + 0.5; // [0, 1]
    return out;
}

// SDF для скругленного прямоугольника
fn rounded_box_sdf(uv: vec2<f32>, size: vec2<f32>, radius: f32) -> f32 {
    let q = abs(uv) - size + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2<f32>(0.0))) - radius;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    // Центрируем UV и учитываем aspect ratio, чтобы углы были идеально круглыми
    let centered_uv = (in.uv - 0.5) * vec2<f32>(uniforms.aspect_ratio, 1.0);
    let half_size = vec2<f32>(uniforms.aspect_ratio, 1.0) * 0.5;
    
    // Радиус с учетом aspect ratio
    let radius = uniforms.corner_radius;
    
    // Расстояние до края окна
    let dist = rounded_box_sdf(centered_uv, half_size, radius);
    
    var color = vec4<f32>(0.0);
    var alpha = 0.0;

    // 1. НЕОНОВЫЙ GLOW (мягкое затухание за пределами рамки)
    let glow_dist = dist - uniforms.border_thickness;
    if (glow_dist < uniforms.glow_radius && glow_dist > -uniforms.border_thickness) {
        // Экспоненциальное затухание для красивого свечения
        let glow_factor = 1.0 - smoothstep(0.0, uniforms.glow_radius, glow_dist);
        color += uniforms.glow_color * glow_factor * 0.6; // 0.6 для мягкости
        alpha = max(alpha, glow_factor * 0.6);
    }

    // 2. ЧЕТКАЯ РАМКА (с антиалиасингом через smoothstep)
    if (dist < uniforms.border_thickness && dist > -0.01) {
        let edge_smooth = smoothstep(uniforms.border_thickness, uniforms.border_thickness - 0.005, dist);
        color += uniforms.border_color * edge_smooth;
        alpha = max(alpha, edge_smooth);
    }

    // 3. СТИЛЬНАЯ ШАПКА (Header)
    let header_height = 0.15 * uniforms.aspect_ratio; // Пропорциональная высота
    let header_top = half_size.y - radius; // Начинается сразу после скругления
    
    if (centered_uv.y > header_top - header_height && dist < 0.0) {
        // Легкий градиент или сплошной стильный цвет
        let header_gradient = 1.0 - (centered_uv.y - (header_top - header_height)) / header_height * 0.3;
        color += uniforms.header_color * header_gradient;
        alpha = max(alpha, 0.95); // Почти непрозрачная шапка
        
        // 4. СОВРЕМЕННАЯ КНОПКА ЗАКРЫТИЯ (Круглая, как в macOS)
        let btn_radius = 0.06 * uniforms.aspect_ratio;
        let btn_center = vec2<f32>(half_size.x - 0.12 * uniforms.aspect_ratio, header_top - header_height * 0.5);
        let btn_dist = length(centered_uv - btn_center);
        
        if (btn_dist < btn_radius) {
            // Красный круг
            color = vec4<f32>(1.0, 0.25, 0.25, 1.0);
            alpha = 1.0;
            
            // Белый крестик внутри (сглаженный)
            let local_btn = (centered_uv - btn_center) / btn_radius;
            let cross_thick = 0.15;
            let is_cross = abs(local_btn.x + local_btn.y) < cross_thick || abs(local_btn.x - local_btn.y) < cross_thick;
            
            if (is_cross) {
                color = vec4<f32>(1.0, 1.0, 1.0, 1.0);
            }
        }
    }

    // Отбрасываем пиксели вне окна (обеспечивает идеальные скругленные углы для всего UI)
    if (dist > 0.005) {
        discard;
    }

    return vec4<f32>(color.rgb, alpha);
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ Шейдер обновлен: SDF, сглаживание, неоновый glow, скругленные углы, стильная кнопка")

# 3. Обновляем инициализацию в app.rs
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.02,
                            header_height: 0.12,
                            _wgsl_explicit_padding: [0.0; 2], // <-- ЖЕЛЕЗНОЕ ПРАВИЛО: явный паддинг
                            border_color: [0.3, 0.3, 0.4, 1.0],
                            header_color: [0.2, 0.2, 0.3, 1.0],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

new_init = '''                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        
                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.015,     // Тонкая рамка
                            corner_radius: 0.08,         // Заметные скругления
                            glow_radius: 0.06,           // Радиус свечения
                            aspect_ratio: aspect,        // Для идеальных кругов
                            border_color: [0.4, 0.5, 0.9, 1.0],  // Неоновый синий
                            header_color: [0.15, 0.15, 0.25, 0.95], // Темное стекло
                            glow_color: [0.5, 0.6, 1.0, 1.0],      // Голубое свечение
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлен с премиальными настройками UI")

print("\n🎉 MS-DOS УНИЧТОЖЕН. Добро пожаловать в футуристический UI.")
