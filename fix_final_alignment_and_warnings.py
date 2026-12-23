print("🔧 Применяем математически точное выравнивание (192 байта) и убираем предупреждения...\n")

# 1. Идеальная Rust структура (ровно 192 байта, зеркально WGSL)
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],         // 16 байт
    pub model_scale: [f32; 4],       // 16 байт
    pub border_thickness: f32,       // 4 байта
    pub _pad_wgsl_alignment: [f32; 3], // 12 байт (явное выравнивание, как делает WGSL неявно)
    pub border_color: [f32; 4],      // 16 байт
    pub view: [[f32; 4]; 4],         // 64 байта
    pub projection: [[f32; 4]; 4],   // 64 байта
} // Итого: 16 + 16 + 4 + 12 + 16 + 64 + 64 = 192 байта'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура ChromeUniforms идеально выровнена (192 байта)")
else:
    print("⚠️ Не удалось найти структуру через regex")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. WGSL структура (зеркально Rust)
wgsl_shader = '''// Chrome Shader: Простой 3D-квад (метод сэндвича)
struct ChromeUniforms {
    model_pos: vec4<f32>,
    model_scale: vec4<f32>,
    border_thickness: f32,
    // WGSL автоматически добавит здесь 12 байт padding для выравнивания следующего vec4
    border_color: vec4<f32>,
    view: mat4x4<f32>,
    projection: mat4x4<f32>,
}

@group(0) @binding(0)
var<uniform> uniforms: ChromeUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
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
    
    let border_scale = uniforms.model_scale.xy + vec2<f32>(uniforms.border_thickness * 2.0);
    let local_pos = vec4<f32>(out_pos.x * border_scale.x, out_pos.y * border_scale.y, -0.01, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    let clip_pos = uniforms.projection * uniforms.view * world_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    return uniforms.border_color;
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ WGSL структура обновлена")

# 3. Обновляем app.rs, чтобы использовать реальные данные из ECS и убрать warnings
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Убираем warning unused variable `glow`
content = content.replace(
    'if let Ok((transform, surface, border, glow)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect)>(entity) {',
    'if let Ok((transform, surface, border, _glow)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect)>(entity) {'
)

# Используем реальные значения из border.config
old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.05, // Толщина рамки в мировых единицах
                            border_color: [0.4, 0.4, 0.9, 1.0], // Синяя рамка
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: border.config.thickness,
                            _pad_wgsl_alignment: [0.0; 3],
                            border_color: border.config.color,
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация обновлена (использует border.config, warnings убраны)")

print("\n🎉 Математически точное выравнивание (192 байта) применено!")
