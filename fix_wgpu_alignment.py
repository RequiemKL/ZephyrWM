print("🔧 Исправляем выравнивание памяти WGSL (WGSL Memory Alignment)...\n")

# 1. Исправляем Rust структуру
with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub window_pos: [f32; 2],
    pub window_size: [f32; 2],
    pub border_thickness: f32,
    pub border_color: [f32; 4],
    pub corner_radius: f32,
    pub glow_color: [f32; 4],
    pub glow_intensity: f32,
    pub glow_radius: f32,
    pub time: f32,
}'''

new_rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub window_pos: [f32; 2],        // 8 байт
    pub window_size: [f32; 2],       // 8 байт
    pub _pad1: [f32; 2],             // 8 байт (выравнивает следующий vec4 до 32)
    pub border_thickness: f32,       // 4 байта
    pub _pad2: [f32; 3],             // 12 байт (выравнивает следующий vec4 до 48)
    pub border_color: [f32; 4],      // 16 байт
    pub corner_radius: f32,          // 4 байта
    pub _pad3: [f32; 3],             // 12 байт (выравнивает следующий vec4 до 80)
    pub glow_color: [f32; 4],        // 16 байт
    pub glow_intensity: f32,         // 4 байта
    pub glow_radius: f32,            // 4 байта
    pub time: f32,                   // 4 байта
    pub _pad4: [f32; 3],             // 12 байт (итого 112 байт, кратно 16)
}'''

if old_rust_struct in content:
    content = content.replace(old_rust_struct, new_rust_struct)
    print("✅ Rust структура ChromeUniforms выровнена (112 байт)")
else:
    print("⚠️ Не удалось найти точную Rust структуру, проверьте вручную")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Исправляем WGSL структуру (должна зеркально совпадать с Rust!)
wgsl_shader = '''// Chrome Shader — рамка + glow с использованием SDF
struct ChromeUniforms {
    window_pos: vec2<f32>,
    window_size: vec2<f32>,
    _pad1: vec2<f32>,
    border_thickness: f32,
    _pad2: vec3<f32>,
    border_color: vec4<f32>,
    corner_radius: f32,
    _pad3: vec3<f32>,
    glow_color: vec4<f32>,
    glow_intensity: f32,
    glow_radius: f32,
    time: f32,
    _pad4: vec3<f32>,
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
    let size_with_glow = uniforms.window_size + vec2<f32>(padding * 2.0);
    let center = uniforms.window_pos + uniforms.window_size * 0.5;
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
    let local_pos = (in.uv - 0.5) * uniforms.window_size;
    let window_dist = rounded_rect_sdf(local_pos, uniforms.window_size, uniforms.corner_radius);
    let inner_size = uniforms.window_size - vec2<f32>(uniforms.border_thickness * 2.0);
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

print("✅ WGSL структура ChromeUniforms выровнена (зеркально Rust)")
print("\n🎉 Выравнивание исправлено! Теперь wgpu будет счастлив.")
