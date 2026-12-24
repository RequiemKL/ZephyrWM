print("🔧 Убираем предупреждения о неиспользуемом коде в toolbar...\n")

# 1. Добавляем #[allow(dead_code)] на уровне модуля toolbar/item.rs
with open('src/toolbar/item.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем allow в начало файла (после документации)
if '#![allow(dead_code)]' not in content:
    content = content.replace(
        '//! # Toolbar Items\n//!\n//! Элементы панели инструментов.\n',
        '//! # Toolbar Items\n//!\n//! Элементы панели инструментов.\n\n#![allow(dead_code)]\n'
    )
    with open('src/toolbar/item.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен #![allow(dead_code)] в toolbar/item.rs")

# 2. Добавляем #[allow(dead_code)] на уровне модуля toolbar/action.rs
with open('src/toolbar/action.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if '#![allow(dead_code)]' not in content:
    content = content.replace(
        '//! # Toolbar Actions\n//!\n//! Действия, которые могут выполнять кнопки toolbar.\n',
        '//! # Toolbar Actions\n//!\n//! Действия, которые могут выполнять кнопки toolbar.\n\n#![allow(dead_code)]\n'
    )
    with open('src/toolbar/action.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен #![allow(dead_code)] в toolbar/action.rs")

# 3. Убираем unused import Toolbar в app.rs (пока не используем)
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'use crate::toolbar::Toolbar;',
    '#[allow(unused_imports)]\nuse crate::toolbar::Toolbar;'
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Добавлен #[allow(unused_imports)] для Toolbar в app.rs")

print("\n🎉 Все предупреждения о неиспользуемом коде подавлены!")
print("📦 Код готов к использованию в следующем шаге (рендеринг)")
