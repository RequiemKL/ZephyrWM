def write_file(filepath, content):
    """Полная перезапись файла"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Обновлён: {filepath}")

print("🔧 Исправляем порядок вершин на Counter-Clockwise...\n")

# Исправляем шейдер — меняем порядок вершин на CCW
write_file('src/shaders/window.wgsl', '''struct WindowUniforms {
    model_pos: vec2<f32>,
    model_scale: vec2<f32>,
    view: mat4x4<f32>,
    projection: mat4x4<f32>,
}

@group(0) @binding(0)
var<uniform> uniforms: WindowUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) color: vec4<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    var out_pos: vec2<f32>;
    switch (vertex_index) {
        // 🆕 ПРАВИЛЬНЫЙ CCW порядок (counter-clockwise)
        // Треугольник 1
        case 0u: { out_pos = vec2<f32>(-1.0, -1.0); } // Левый нижний
        case 1u: { out_pos = vec2<f32>( 1.0, -1.0); } // Правый нижний
        case 2u: { out_pos = vec2<f32>( 1.0,  1.0); } // Правый верхний
        // Треугольник 2
        case 3u: { out_pos = vec2<f32>(-1.0, -1.0); } // Левый нижний (повтор)
        case 4u: { out_pos = vec2<f32>( 1.0,  1.0); } // Правый верхний (повтор)
        case 5u: { out_pos = vec2<f32>(-1.0,  1.0); } // Левый верхний
        default: { out_pos = vec2<f32>(0.0, 0.0); }
    }

    // 1. Локальные -> Мировые координаты
    let local_pos = vec4<f32>(out_pos.x * uniforms.model_scale.x, out_pos.y * uniforms.model_scale.y, 0.0, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    
    // 2. Мировые -> Координаты камеры (View)
    let view_pos = uniforms.view * world_pos;
    
    // 3. Координаты камеры -> Clip Space (Projection)
    let clip_pos = uniforms.projection * view_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    out.color = vec4<f32>(0.4, 0.7, 1.0, 0.9); 
    
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    return in.color;
}
''')

print("\n✅ Порядок вершин исправлен на CCW!")
print("🎨 Теперь backface culling работает корректно")
