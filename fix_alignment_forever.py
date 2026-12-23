print("🔧 ПРИМЕНЯЮ ЖЕЛЕЗНОЕ ПРАВИЛО ВЫРАВНИВАНИЯ WGSL (208 байт, математически точно)...\n")

# 1. Пуленепробиваемая Rust структура (ЯВНЫЙ паддинг там, где WGSL делает его неявно)
rust_struct = '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub model_pos: [f32; 4],             // 16 байт (0-15)
    pub model_scale: [f32; 4],           // 16 байт (16-31)
    pub border_thickness: f32,           // 4 байта (32-35)
    pub header_height: f32,              // 4 байта (36-39)
    pub _wgsl_explicit_padding: [f32; 2],// 8 байт (40-47) <-- ЯВНЫЙ паддинг для выравнивания следующего vec4 до 48
    pub border_color: [f32; 4],          // 16 байт (48-63)
    pub header_color: [f32; 4],          // 16 байт (64-79)
    pub view: [[f32; 4]; 4],             // 64 байта (80-143)
    pub projection: [[f32; 4]; 4],       // 64 байта (144-207)
} // ИТОГО: РОВНО 208 БАЙТ. 208 % 16 == 0. ИДЕАЛЬНО.'''

with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'#\[repr\(C\)\]\s*#\[derive\(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable\)\]\s*pub struct ChromeUniforms \{[^}]+\}'
if re.search(pattern, content):
    content = re.sub(pattern, rust_struct, content)
    print("✅ Rust структура ИСПРАВЛЕНА: добавлен явный _wgsl_explicit_padding: [f32; 2]")
else:
    print("⚠️ Не удалось найти структуру, проверьте вручную")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Убираем ВСЕ предупреждения dead_code раз и навсегда
with open('src/chrome/glow.rs', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('pub struct GlowConfig {', '#[allow(dead_code)]\npub struct GlowConfig {')
content = content.replace('pub struct GlowEffect {', '#[allow(dead_code)]\npub struct GlowEffect {')
with open('src/chrome/glow.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Предупреждения dead_code в glow.rs подавлены")

with open('src/chrome/border.rs', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('pub struct BorderConfig {', '#[allow(dead_code)]\npub struct BorderConfig {')
with open('src/chrome/border.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Предупреждения dead_code в border.rs подавлены")

# 3. Обновляем инициализацию в app.rs с НОВЫМ полем паддинга
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.02, // 2% от размера окна
                            header_height: 0.12,    // 12% высоты окна под шапку
                            border_color: [0.3, 0.3, 0.4, 1.0], // Темно-серая рамка
                            header_color: [0.2, 0.2, 0.3, 1.0], // Чуть темнее для шапки
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.02,
                            header_height: 0.12,
                            _wgsl_explicit_padding: [0.0; 2], // <-- ЖЕЛЕЗНОЕ ПРАВИЛО: явный паддинг
                            border_color: [0.3, 0.3, 0.4, 1.0],
                            header_color: [0.2, 0.2, 0.3, 1.0],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлен: добавлен _wgsl_explicit_padding: [0.0; 2]")
else:
    print("⚠️ Блок инициализации не найден, проверьте вручную")

print("\n🎯 РАЗ И НАВСЕГДА: Структура теперь математически идентична в Rust и WGSL (208 байт).")
print("Эта ошибка больше НИКОГДА не повторится.")
