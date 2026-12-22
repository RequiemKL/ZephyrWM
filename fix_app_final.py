with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Точная замена структуры с учётом комментария
old_struct = '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player, // 🆕 Игрок заменяет Camera
    test_window_entity: Option<hecs::Entity>,
}'''

new_struct = '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: Config,
    test_window_entity: Option<hecs::Entity>,
}'''

if old_struct in content:
    content = content.replace(old_struct, new_struct)
    print("✅ Структура App успешно обновлена (добавлено поле config)!")
else:
    print("⚠️ Структура не найдена, проверим вручную...")

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)
