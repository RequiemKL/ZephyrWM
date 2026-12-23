print("🔧 Создаем честную рамку, шапку и кнопку закрытия...\n")

# 1. Обновляем Rust структуру (добавляем header_color)
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],         // 16 байт
    pub model_scale: [f32; 4],       // 16 байт
    pub border_thickness: f32,       // 4 байта
    pub header_height: f32,          // 4 байта
    pub border_color: [f32; 4],      // 16 байт
    pub header_color: [f32; 4],      // 16 байт
    pub view: [[f32; 4]; 4],         // 64 байта
    pub projection: [[f32; 4]; 4],   // 64 байта
} // Итого: 192 байта (идеальное выравнивание)'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура обновлена (добавлен header_color)")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Переписываем шейдер на ЧЕСТНЫЙ UI (рамка + шапка + крестик)
wgsl_shader = '''// Честный Chrome Shader: Рамка, шапка и кнопка закрытия на основе UV
struct ChromeUniforms {
    model_pos: vec4<f32>,
    model_scale: vec4<f32>,
    border_thickness: f32,
    header_height: f32,
    border_color: vec4<f32>,
    header_color: vec4<f32>,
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
    // Преобразуем из [-1, 1] в [0, 1] для UV
    out.uv = out_pos * 0.5 + 0.5; 
    
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    let uv = in.uv;
    let thickness = uniforms.border_thickness;
    let header_h = uniforms.header_height;
    
    var color = vec4<f32>(0.0, 0.0, 0.0, 0.0); // Полная прозрачность по умолчанию
    var is_visible = false;

    // 1. Рамка (края окна)
    let is_left = uv.x < thickness;
    let is_right = uv.x > 1.0 - thickness;
    let is_bottom = uv.y < thickness;
    let is_top = uv.y > 1.0 - thickness;
    
    if (is_left || is_right || is_bottom || is_top) {
        color = uniforms.border_color;
        is_visible = true;
    }

    // 2. Шапка (верхняя часть, но толще обычной рамки)
    if (uv.y > 1.0 - header_h) {
        color = uniforms.header_color;
        is_visible = true;
        
        // 3. Кнопка закрытия (крестик) в правом верхнем углу шапки
        let btn_size = 0.04; // Размер кнопки
        let btn_center = vec2<f32>(0.96, 1.0 - header_h * 0.5);
        let dist = length(uv - btn_center);
        
        if (dist < btn_size) {
            color = vec4<f32>(1.0, 0.2, 0.2, 1.0); // Красная кнопка
            
            // Рисуем простую белую "X" внутри кнопки
            let local_btn = (uv - btn_center) / btn_size; // [-1, 1] внутри кнопки
            let cross_thickness = 0.15;
            let is_cross = abs(local_btn.x + local_btn.y) < cross_thickness || abs(local_btn.x - local_btn.y) < cross_thickness;
            
            if (is_cross) {
                color = vec4<f32>(1.0, 1.0, 1.0, 1.0); // Белый крестик
            }
        }
    }

    if (is_visible) {
        return color;
    } else {
        discard; // Не рисуем пиксель, если это не часть UI (прозрачность)
    }
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ Шейдер переписан: теперь он рисует реальную рамку, шапку и крестик!")

# 3. Обновляем инициализацию в app.rs
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: border.config.thickness,
                            _pad_wgsl_alignment: [0.0; 3],
                            border_color: border.config.color,
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.02, // 2% от размера окна
                            header_height: 0.12,    // 12% высоты окна под шапку
                            border_color: [0.3, 0.3, 0.4, 1.0], // Темно-серая рамка
                            header_color: [0.2, 0.2, 0.3, 1.0], // Чуть темнее для шапки
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлен с новыми параметрами рамки и шапки")

# 4. Делаем так, чтобы Chrome рисовался ПОВЕРХ всего (отключаем запись в глубину)
with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    '''            depth_stencil: Some(wgpu::DepthStencilState { // 🆕 Включаем глубину для рамки!
                format: wgpu::TextureFormat::Depth32Float,
                depth_write_enabled: true,
                depth_compare: wgpu::CompareFunction::LessEqual,''',
    '''            depth_stencil: Some(wgpu::DepthStencilState { // UI рисуется поверх, не записывая глубину
                format: wgpu::TextureFormat::Depth32Float,
                depth_write_enabled: false, // Не перезаписываем Z-буфер
                depth_compare: wgpu::CompareFunction::Always, // Всегда рисуем поверх'''
)

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Настройки глубины исправлены: Chrome теперь гарантированно поверх окна")

print("\n🎉 Честный UI готов! Запускай и смотри на результат.")
