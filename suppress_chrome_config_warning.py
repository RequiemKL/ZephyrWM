print("🔧 Убираем warning о неиспользуемых полях ChromeConfig...\n")

with open('src/config.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем #[allow(dead_code)] перед ChromeConfig
content = content.replace(
    'pub struct ChromeConfig {',
    '#[allow(dead_code)]\npub struct ChromeConfig {'
)

with open('src/config.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Добавлен #[allow(dead_code)] для ChromeConfig")
