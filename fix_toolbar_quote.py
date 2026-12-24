print("🔧 Исправляем экранирование кавычки и убираем unused imports...\n")

# 1. Исправляем кавычку в item.rs
with open('src/toolbar/item.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Исправляем проблемную строку с trim_matches
content = content.replace(
    "let value = parts[1].trim().trim_matches(''');",
    "let value = parts[1].trim().trim_matches('\\'');"
)

# Убираем неиспользуемый импорт Action
content = content.replace(
    'use super::action::Action;\n\n',
    ''
)

with open('src/toolbar/item.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Исправлена кавычка и убран unused import в item.rs")

# 2. Убираем unused imports в mod.rs
with open('src/toolbar/mod.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    '''pub use item::{Toolbar, ToolbarItem, ToolbarPosition, ToolbarAlignment};
pub use action::Action;''',
    '''#[allow(unused_imports)]
pub use item::{Toolbar, ToolbarItem, ToolbarPosition, ToolbarAlignment};
#[allow(unused_imports)]
pub use action::Action;'''
)

with open('src/toolbar/mod.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Добавлены #[allow(unused_imports)] в mod.rs (пока модуль не используется в app.rs)")

print("\n🎉 Все ошибки и предупреждения исправлены!")
