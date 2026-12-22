// Структура данных, которую мы передаем из Rust (Uniform Buffer)
struct WindowUniforms {
    position: vec2<f32>, // X, Y (в нормализованных координатах от -1.0 до 1.0)
    scale: vec2<f32>,    // Ширина и высота
}

@group(0) @binding(0)
var<uniform> uniforms: WindowUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) color: vec4<f32>,
}

// Вершинный шейдер: генерирует 4 угла прямоугольника через switch (без буфера вершин)
@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    // Пуленепробиваемый способ задать 6 вершин (2 треугольника = 1 квад)
    var out_pos: vec2<f32>;
    switch (vertex_index) {
        case 0u: { out_pos = vec2<f32>(-1.0, -1.0); } // Левый нижний
        case 1u: { out_pos = vec2<f32>( 1.0, -1.0); } // Правый нижний
        case 2u: { out_pos = vec2<f32>(-1.0,  1.0); } // Левый верхний
        case 3u: { out_pos = vec2<f32>(-1.0,  1.0); } // Левый верхний (повтор)
        case 4u: { out_pos = vec2<f32>( 1.0, -1.0); } // Правый нижний (повтор)
        case 5u: { out_pos = vec2<f32>( 1.0,  1.0); } // Правый верхний
        default: { out_pos = vec2<f32>(0.0, 0.0); }
    }

    // Применяем масштаб и позицию из ECS
    let transformed_pos = out_pos * uniforms.scale + uniforms.position;

    var out: VertexOutput;
    out.position = vec4<f32>(transformed_pos, 0.0, 1.0);
    
    // Цвет Zephyr: светло-голубой с легкой прозрачностью для "стеклянного" эффекта окна
    out.color = vec4<f32>(0.4, 0.7, 1.0, 0.9); 
    
    return out;
}

// Фрагментный шейдер: просто возвращает цвет
@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    return in.color;
}
