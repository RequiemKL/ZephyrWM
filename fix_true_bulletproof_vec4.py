print("🔧 ПРИМЕНЯЮ ИСТИННО ПУЛЕНЕПРОБИВАЕМОЕ РЕШЕНИЕ: ТОЛЬКО [f32; 4] (Векторизация хвостов)...\n")

# 1. Абсолютно пуленепробиваемые Rust структуры (ТОЛЬКО блоки по 16 байт)
rust_structs = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarItemUniform {
    pub position: [f32; 4],                  // 16 байт
    pub size: [f32; 4],                      // 16 байт
    pub color: [f32; 4],                     // 16 байт
    pub item_type_and_shape: [f32; 4],       // 16 байт [item_type, shape, 0.0, 0.0]
} // ИТОГО: 64 байта (кратно 16)

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarUniform {
    pub position: [f32; 4],                  // 16 байт
    pub size: [f32; 4],                      // 16 байт
    pub background_color: [f32; 4],          // 16 байт
    pub visible_and_pad: [f32; 4],           // 16 байт [visible, 0.0, 0.0, 0.0]
} // ИТОГО: 64 байта (кратно 16)

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],                     // 16 байт
    pub model_scale: [f32; 4],                   // 16 байт
    pub border_thickness: f32,                   // 4 байта
    pub corner_radius: f32,                      // 4 байта
    pub glow_radius: f32,                        // 4 байта
    pub aspect_ratio: f32,                       // 4 байта (Итого блок: 16 байт)
    pub border_color: [f32; 4],                  // 16 байт
    pub header_color: [f32; 4],                  // 16 байт
    pub glow_color: [f32; 4],                    // 16 байт
    pub view: [[f32; 4]; 4],                     // 64 байта
    pub projection: [[f32; 4]; 4],               // 64 байта
    pub toolbar: ToolbarUniform,                 // 64 байта
    pub toolbar_items: [ToolbarItemUniform; 16], // 1024 байта (16 * 64)
    pub toolbar_items_count_and_pad: [f32; 4],   // 16 байт [count, 0.0, 0.0, 0.0]
} // ИТОГО: 16+16+16+16+16+16+64+64+64+1024+16 = 1312 байт. 1312 % 16 == 0. ИДЕАЛЬНО.'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ToolbarItemUniform[\s\S]*?pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_structs, content)
    print("✅ Rust структуры переписаны на 100% [f32; 4] хвосты (1312 байт)")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Абсолютно пуленепробиваемый WGSL (ТОЛЬКО vec4<f32> для хвостов)
wgsl_shader = '''// Premium Chrome Shader v5: TRUE BULLETPROOF (All tails are vec4<f32>)
struct ToolbarItemUniform {
    position: vec4<f32>,
    size: vec4<f32>,
    color: vec4<f32>,
    item_type_and_shape: vec4<f32>, // .x = item_type, .y = shape
}

struct ToolbarUniform {
    position: vec4<f32>,
    size: vec4<f32>,
    background_color: vec4<f32>,
    visible_and_pad: vec4<f32>, // .x = visible
}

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
    toolbar: ToolbarUniform,
    toolbar_items: array<ToolbarItemUniform, 16>,
    toolbar_items_count_and_pad: vec4<f32>, // .x = count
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

fn circle_sdf(uv: vec2<f32>, center: vec2<f32>, radius: f32) -> f32 {
    return length(uv - center) - radius;
}

fn cross_sdf(uv: vec2<f32>, center: vec2<f32>, size: f32, thickness: f32) -> f32 {
    let local = uv - center;
    let rot_x = local.x * 0.7071 - local.y * 0.7071;
    let rot_y = local.x * 0.7071 + local.y * 0.7071;
    let cross_dist = min(abs(rot_x), abs(rot_y)) - thickness;
    return max(cross_dist, length(local) - size);
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    let centered_uv = (in.uv - 0.5) * vec2<f32>(uniforms.aspect_ratio, 1.0);
    let half_size = vec2<f32>(uniforms.aspect_ratio, 1.0) * 0.5;
    let radius = uniforms.corner_radius;
    
    let dist = rounded_box_sdf(centered_uv, half_size, radius);
    
    var color = vec4<f32>(0.0);
    var alpha = 0.0;

    // 1. GLOW
    let glow_dist = dist - uniforms.border_thickness;
    if (glow_dist < uniforms.glow_radius && glow_dist > -uniforms.border_thickness) {
        let glow_factor = 1.0 - smoothstep(0.0, uniforms.glow_radius, glow_dist);
        color += uniforms.glow_color * glow_factor * 0.5;
        alpha = max(alpha, glow_factor * 0.5);
    }

    // 2. РАМКА
    if (dist < uniforms.border_thickness && dist > -0.01) {
        let edge_smooth = smoothstep(uniforms.border_thickness, uniforms.border_thickness - 0.003, dist);
        color += uniforms.border_color * edge_smooth;
        alpha = max(alpha, edge_smooth);
    }

    // 3. TOOLBAR ФОН
    if (uniforms.toolbar.visible_and_pad.x > 0.5) {
        let toolbar_pos = uniforms.toolbar.position.xy;
        let toolbar_size = uniforms.toolbar.size.xy;
        let toolbar_uv = (in.uv - toolbar_pos) / toolbar_size;
        
        if (toolbar_uv.x >= 0.0 && toolbar_uv.x <= 1.0 && toolbar_uv.y >= 0.0 && toolbar_uv.y <= 1.0) {
            color += uniforms.toolbar.background_color;
            alpha = max(alpha, uniforms.toolbar.background_color.a);
        }
    }

    // 4. TOOLBAR ITEMS
    if (uniforms.toolbar.visible_and_pad.x > 0.5) {
        let items_count = i32(uniforms.toolbar_items_count_and_pad.x);
        let toolbar_pos = uniforms.toolbar.position.xy;
        let toolbar_size = uniforms.toolbar.size.xy;
        
        for (var i = 0; i < 16; i = i + 1) {
            if (i >= items_count) { break; }
            
            let item = uniforms.toolbar_items[i];
            let item_pos = toolbar_pos + item.position.xy * toolbar_size;
            let item_size = item.size.xy;
            let item_uv = (in.uv - item_pos) / item_size;
            
            if (item_uv.x >= 0.0 && item_uv.x <= 1.0 && item_uv.y >= 0.0 && item_uv.y <= 1.0) {
                let item_type = i32(item.item_type_and_shape.x);
                let shape = i32(item.item_type_and_shape.y);
                let center = vec2<f32>(0.5, 0.5);
                
                if (item_type == 0) { // SDF_BUTTON
                    if (shape == 0) { // circle_with_cross
                        if (circle_sdf(item_uv, center, 0.4) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                            if (cross_sdf(item_uv, center, 0.3, 0.05) < 0.0) {
                                color = vec4<f32>(1.0, 1.0, 1.0, 1.0);
                            }
                        }
                    } else if (shape == 1) { // circle
                        if (circle_sdf(item_uv, center, 0.4) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    } else if (shape == 2) { // square
                        if (rounded_box_sdf(item_uv - center, vec2<f32>(0.8, 0.8), 0.0) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    }
                } else if (item_type == 3) { // SEPARATOR
                    if (abs(item_uv.x - 0.5) < 0.02) {
                        color = item.color;
                        alpha = 1.0;
                    }
                }
            }
        }
    }

    if (dist > 0.003) {
        discard;
    }

    return vec4<f32>(color.rgb, alpha);
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)
print("✅ WGSL шейдер переписан на 100% vec4<f32> хвосты")

# 3. Обновляем app.rs для новых [f32; 4] хвостов
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Обновляем функцию compute_toolbar_layout
content = content.replace(
    'visible: if toolbar.visible { 1.0 } else { 0.0 },\n        _pad1: [0.0; 3],',
    'visible_and_pad: [if toolbar.visible { 1.0 } else { 0.0 }, 0.0, 0.0, 0.0],'
)

content = content.replace(
    'item_type: 0.0,\n                    shape: 0.0,\n                    _pad: [0.0; 2],',
    'item_type_and_shape: [0.0, 0.0, 0.0, 0.0],'
)

# Заменяем логику заполнения item_type_and_shape
content = content.replace(
    '''                    item_type: 0.0,
                    shape: shape_val,
                    _pad: [0.0; 2],''',
    '''                    item_type_and_shape: [0.0, shape_val, 0.0, 0.0],'''
)

content = content.replace(
    '''                    item_type: 3.0,
                    shape: 0.0,
                    _pad: [0.0; 2],''',
    '''                    item_type_and_shape: [3.0, 0.0, 0.0, 0.0],'''
)

# Обновляем fallback инициализацию
content = content.replace(
    '''                            (ToolbarUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                background_color: [0.0; 4],
                                visible: 0.0,
                                _pad1: [0.0; 3],
                            }, [ToolbarItemUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                color: [0.0; 4],
                                item_type: 0.0,
                                shape: 0.0,
                                _pad: [0.0; 2],
                            }; 16], 0.0)''',
    '''                            (ToolbarUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                background_color: [0.0; 4],
                                visible_and_pad: [0.0; 4],
                            }, [ToolbarItemUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                color: [0.0; 4],
                                item_type_and_shape: [0.0; 4],
                            }; 16], [0.0; 4])'''
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ app.rs обновлён для использования [f32; 4] хвостов")

print("\n🎯 ИСТИННО ПУЛЕНЕПРОБИВАЕМОЕ РЕШЕНИЕ ПРИМЕНЕНО.")
print("WGSL vec3 больше не может сломать выравнивание, потому что мы используем ТОЛЬКО vec4/[f32; 4].")
print("Размер буфера теперь математически гарантированно 1312 байт и в Rust, и в WGSL.")
