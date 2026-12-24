print("🔧 Добавляем рендеринг toolbars в chrome shader...\n")

# 1. Обновляем ChromeUniforms — добавляем поля для toolbar
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarItemUniform {
    pub position: [f32; 2],  // X, Y позиция относительно toolbar (0..1)
    pub size: [f32; 2],      // Ширина, высота
    pub color: [f32; 4],
    pub item_type: f32,      // 0.0 = button, 1.0 = text, 2.0 = spacer, 3.0 = separator
    pub shape: f32,          // 0.0 = circle_with_cross, 1.0 = circle, 2.0 = square
    pub _pad: [f32; 2],      // Выравнивание до 32 байт
} // 32 байта

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ToolbarUniform {
    pub position: [f32; 2],  // X, Y (0..1)
    pub size: [f32; 2],      // Ширина, высота (0..1)
    pub background_color: [f32; 4],
    pub visible: f32,        // 0.0 или 1.0
    pub _pad1: [f32; 3],     // Выравнивание
} // 32 байта

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],             // 16 байт
    pub model_scale: [f32; 4],           // 16 байт
    pub border_thickness: f32,           // 4 байта
    pub corner_radius: f32,              // 4 байта
    pub glow_radius: f32,                // 4 байта
    pub aspect_ratio: f32,               // 4 байта
    pub border_color: [f32; 4],          // 16 байт
    pub header_color: [f32; 4],          // 16 байт
    pub glow_color: [f32; 4],            // 16 байт
    pub view: [[f32; 4]; 4],             // 64 байта
    pub projection: [[f32; 4]; 4],       // 64 байта
    pub toolbar: ToolbarUniform,         // 32 байта
    pub toolbar_items: [ToolbarItemUniform; 16], // 512 байт (16 items * 32 байта)
    pub toolbar_items_count: f32,        // 4 байта
    pub _pad_final: [f32; 3],            // 12 байт
} // Итого: 16+16+16+16+16+16+64+64+32+512+4+12 = 768 байт (кратно 16)'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    # Добавляем новые структуры перед ChromeUniforms
    new_structs = rust_struct.split('pub struct ChromeUniforms')[0]
    content = re.sub(pattern, new_structs + 'pub struct ChromeUniforms' + rust_struct.split('pub struct ChromeUniforms')[1], content)
    print("✅ ChromeUniforms обновлён (добавлены toolbar и toolbar_items)")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("📦 Следующий шаг: обновить chrome.wgsl для рендеринга toolbars")
