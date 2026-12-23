print("🔧 Переходим на надежный 3D-метод 'Сэндвич' для рамки...\n")

# 1. Обновляем ChromeUniforms: добавляем view и projection, убираем лишний мусор
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],         // 16 байт
    pub model_scale: [f32; 4],       // 16 байт
    pub border_thickness: f32,       // 4 байта
    pub border_color: [f32; 4],      // 16 байт
    pub view: [[f32; 4]; 4],         // 64 байта
    pub projection: [[f32; 4]; 4],   // 64 байта
} // Итого: 176 байт (кратно 16)'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура ChromeUniforms обновлена (добавлены view и projection)")
else:
    print("⚠️ Не удалось найти структуру через regex")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Переписываем chrome.wgsl на простой 3D-квад (без SDF, без скринспейса!)
wgsl_shader = '''// Chrome Shader: Простой 3D-квад, который чуть больше окна и находится чуть позади него.
struct ChromeUniforms {
    model_pos: vec4<f32>,
    model_scale: vec4<f32>,
    border_thickness: f32,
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
    
    // 1. Делаем квад чуть больше окна (добавляем толщину рамки)
    let border_scale = uniforms.model_scale.xy + vec2<f32>(uniforms.border_thickness * 2.0);
    
    // 2. Сдвигаем его ЧУТЬ-ЧУТЬ позади окна по оси Z (-0.01), чтобы основное окно его перекрывало
    let local_pos = vec4<f32>(out_pos.x * border_scale.x, out_pos.y * border_scale.y, -0.01, 1.0);
    
    // 3. Переносим в мировые координаты
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    
    // 4. Применяем матрицы камеры и проекции (ЧЕСТНЫЙ 3D!)
    let clip_pos = uniforms.projection * uniforms.view * world_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    // Просто возвращаем цвет рамки. Центр будет закрыт основным окном!
    return uniforms.border_color;
}
'''

with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
    f.write(wgsl_shader)

print("✅ chrome.wgsl переписан на честный 3D-рендер (метод сэндвича)")

# 3. Обновляем инициализацию в app.rs
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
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

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.05, // Толщина рамки в мировых единицах
                            border_color: [0.4, 0.4, 0.9, 1.0], // Синяя рамка
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация ChromeUniforms в app.rs обновлена")
else:
    print("⚠️ Блок инициализации не найден, проверь вручную")

# 4. Включаем Depth Test для Chrome Pass в renderer.rs
with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    '''            depth_stencil: None, // Chrome рендерится поверх всего''',
    '''            depth_stencil: Some(wgpu::DepthStencilState { // 🆕 Включаем глубину для рамки!
                format: wgpu::TextureFormat::Depth32Float,
                depth_write_enabled: true,
                depth_compare: wgpu::CompareFunction::LessEqual,
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),'''
)

# И добавляем depth attachment в chrome pass
content = content.replace(
    '''            let mut chrome_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("Chrome Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Load, // Загружаем существующий контент
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,''',
    '''            let mut chrome_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("Chrome Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Load,
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                    view: &self.depth_texture_view,
                    depth_ops: Some(wgpu::Operations {
                        load: wgpu::LoadOp::Load, // Не очищаем, проверяем глубину
                        store: wgpu::StoreOp::Store,
                    }),
                    stencil_ops: None,
                }),'''
)

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Depth Test включен для Chrome Pass")
print("\n🎉 Метод 'Сэндвич' применен! Рамка теперь честный 3D-объект.")
