print("🎨 ФИНАЛЬНАЯ ПОЛИРОВКА: Исправляем масштаб, делаем шапку элегантной, а крестик — идеальным...\n")

# 1. Структура остается 224 байта (ЖЕЛЕЗНОЕ ПРАВИЛО)
# Мы просто обновим значения, которые передаем в неё.

# 2. ПЕРЕПИСЫВАЕМ ШЕЙДЕР (Исправление масштаба и SDF)
wgsl_shader = '''// Premium Chrome Shader v2: Correct scaling, elegant header, perfect SDF cross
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
    
    // 🛠️ КЛЮЧЕВОЕ ИСПРАВЛЕНИЕ: Рамка должна быть БОЛЬШЕ окна, чтобы обрамлять его, а не прятаться под ним.
    let border_scale = uniforms.model_scale.xy + vec2<f32>(uniforms.border_thickness * 3.0);
    let local_pos = vec4<f32>(out_pos.x * border_scale.x, out_pos.y * border_scale.y, 0.001, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    let clip_pos = uniforms.projection * uniforms.view * world_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    out.uv = out_pos * 0.5 + 0.5;
    return out;
}

fn rounded_box_sdf(uv: vec2<f32>, size: vec2<f32>, radius: f32) -> f32 {
    let q = abs(uv) - size + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2<f32>(0.0))) - radius;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    let centered_uv = (in.uv - 0.5) * vec2<f32>(uniforms.aspect_ratio, 1.0);
    let half_size = vec2<f32>(uniforms.aspect_ratio, 1.0) * 0.5;
    let radius = uniforms.corner_radius;
    
    let dist = rounded_box_sdf(centered_uv, half_size, radius);
    
    var color = vec4<f32>(0.0);
    var alpha = 0.0;

    // 1. ТОНКИЙ НЕОНОВЫЙ GLOW (только снаружи)
    let glow_dist = dist - uniforms.border_thickness;
    if (glow_dist < uniforms.glow_radius && glow_dist > -uniforms.border_thickness) {
        let glow_factor = 1.0 - smoothstep(0.0, uniforms.glow_radius, glow_dist);
        color += uniforms.glow_color * glow_factor * 0.5;
        alpha = max(alpha, glow_factor * 0.5);
    }

    // 2. ИДЕАЛЬНО ГЛАДКАЯ ТОНКАЯ РАМКА
    if (dist < uniforms.border_thickness && dist > -0.01) {
        let edge_smooth = smoothstep(uniforms.border_thickness, uniforms.border_thickness - 0.003, dist);
        color += uniforms.border_color * edge_smooth;
        alpha = max(alpha, edge_smooth);
    }

    // 3. ЭЛЕГАНТНАЯ ШАПКА (теперь это тонкий акцент сверху, а не огромный блок)
    let header_height = 0.04; // Всего 4% высоты - стильно и минималистично
    let top_edge = half_size.y - radius;
    
    if (centered_uv.y > top_edge - header_height && dist < 0.0) {
        // Мягкий градиент для шапки
        let grad = 1.0 - (centered_uv.y - (top_edge - header_height)) / header_height * 0.4;
        color += uniforms.header_color * grad;
        alpha = max(alpha, 0.9);
        
        // 4. ИДЕАЛЬНЫЙ SDF КРЕСТИК (тонкий, сглаженный, как в macOS)
        let btn_radius = 0.05 * uniforms.aspect_ratio;
        let btn_center = vec2<f32>(half_size.x - 0.1 * uniforms.aspect_ratio, top_edge - header_height * 0.5);
        let btn_dist = length(centered_uv - btn_center);
        
        if (btn_dist < btn_radius) {
            // Темно-красный круг кнопки
            color = vec4<f32>(0.8, 0.2, 0.2, 1.0);
            alpha = 1.0;
            
            // Рисуем тонкий крестик через поворот координат на 45 градусов
            let local_btn = (centered_uv - btn_center) / btn_radius; // [-1, 1]
            let rot_x = local_btn.x * 0.7071 - local_btn.y * 0.7071;
            let rot_y = local_btn.x * 0.7071 + local_btn.y * 0.7071;
            
            // Толщина линий крестика (очень тонкая, 0.04)
            let cross_sdf = min(abs(rot_x), abs(rot_y)) - 0.04;
            
            // Сглаживание краев крестика
            let cross_smooth = 1.0 - smoothstep(0.0, 0.02, cross_sdf);
            if (cross_smooth > 0.0) {
                color = vec4<f32>(1.0, 1.0, 1.0, 1.0); // Белый крестик
            }
        }
    }

    // Отбрасываем всё, что выходит за пределы скругленного угла
    if (dist > 0.003) {
        discard;
    }

    return vec4<f32>(color.rgb, alpha);
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ Шейдер обновлен: рамка теперь обрамляет окно, шапка тонкая, крестик идеальный SDF")

# 3. Обновляем значения в app.rs на более элегантные
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let size = window.inner_size();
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

new_init = '''                        let size = window.inner_size();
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
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлен: уменьшена толщина рамки и размер шапки для элегантности")

print("\n🎉 MS-DOS ОСТАЛСЯ В ПРОШЛОМ. Теперь это премиальный, сбалансированный UI.")
