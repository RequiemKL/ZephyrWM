print("🔧 Исправляем разыменование ссылок в compute_toolbar_layout...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Исправляем обе проблемные строки (для SdfButton и Separator)
# Добавляем * для разыменования offset_y и offset_x

# Для SdfButton
content = content.replace(
    'crate::toolbar::ToolbarItem::SdfButton { shape, color, action, offset_x, offset_y, .. } => {',
    'crate::toolbar::ToolbarItem::SdfButton { shape, color, action, offset_x, offset_y, .. } => {\n                let offset_x = *offset_x;\n                let offset_y = *offset_y;'
)

# Для Separator
content = content.replace(
    'crate::toolbar::ToolbarItem::Separator { color, offset_x, offset_y } => {',
    'crate::toolbar::ToolbarItem::Separator { color, offset_x, offset_y } => {\n                let offset_x = *offset_x;\n                let offset_y = *offset_y;'
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Добавлены разыменования offset_x и offset_y")
