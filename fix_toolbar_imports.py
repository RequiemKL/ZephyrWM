print("🔧 Добавляем импорты ToolbarUniform и ToolbarItemUniform в app.rs...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Обновляем импорт renderer, добавляя новые структуры
old_import = 'use crate::renderer::{ChromeUniforms, Renderer, WindowUniforms};'
new_import = 'use crate::renderer::{ChromeUniforms, Renderer, ToolbarItemUniform, ToolbarUniform, WindowUniforms};'

if old_import in content:
    content = content.replace(old_import, new_import)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Импорты добавлены!")
else:
    print("⚠️ Старый импорт не найден, проверь вручную")
