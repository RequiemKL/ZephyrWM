# 1. Убираем pub mod chrome из components/mod.rs
with open('src/components/mod.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace('pub mod chrome;\n', '')

with open('src/components/mod.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Убран pub mod chrome из components/mod.rs")

# 2. Добавляем mod chrome в main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'mod chrome;' not in content:
    content = content.replace(
        'mod player;',
        'mod player;\nmod chrome;  // 🆕 Визуальная оболочка окон (рамка + glow)'
    )
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен mod chrome в main.rs")
else:
    print("ℹ️ mod chrome уже есть в main.rs")
