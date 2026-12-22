with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Убираем лишнее разыменование *
content = content.replace(
    'let pressed = *state == ElementState::Pressed;',
    'let pressed = state == ElementState::Pressed;'
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Исправлено разыменование ElementState")
