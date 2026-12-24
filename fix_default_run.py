print("🔧 Добавляем default-run в Cargo.toml...\n")

with open('Cargo.toml', 'r', encoding='utf-8') as f:
    content = f.read()

if 'default-run' not in content:
    # Добавляем после [package]
    content = content.replace(
        '[package]',
        '[package]\ndefault-run = "zephyrwm"'
    )
    with open('Cargo.toml', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен default-run = \"zephyrwm\"")
else:
    print("ℹ️ default-run уже есть")
