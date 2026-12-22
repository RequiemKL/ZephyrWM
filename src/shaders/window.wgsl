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

// Вершинный шейдер: генерирует 4 угла прямоугольника на основе position и scale
@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    // Координаты 4 углов квада (от -1.0 до 1.0)
    let pos = array<vec2<f32>, 6>(
        vec2<f32>(-1.0, -1.0), // Левый нижний
        vec2<f32>( 1.0, -1.0), // Правый нижний
        vec2<f32>(-1.0,  1.0), // Левый верхний
        vec2<f32>(-1.0,  1.0), // Левый верхний (повтор для треугольника 2)
        vec2<f32>( 1.0, -1.0), // Правый нижний (повтор)
        vec2<f32>( 1.0,  1.0), // Правый верхний
    );

    // Применяем масштаб и позицию из ECS
    let transformed_pos = pos[vertex_index] * uniforms.scale + uniforms.position;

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
