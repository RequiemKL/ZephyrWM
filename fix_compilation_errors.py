def replace_in_file(filepath, old_str, new_str):
    """Точечная замена"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if old_str in content:
        content = content.replace(old_str, new_str)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Исправлено: {filepath}")
        return True
    else:
        print(f"⚠️ Не найдено в {filepath}")
        return False

print("🔧 Исправляем ошибки компиляции...\n")

# 1. Добавляем config в структуру App
replace_in_file('src/app.rs',
    '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    test_window_entity: Option<hecs::Entity>,
}''',
    '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: crate::config::Config,
    test_window_entity: Option<hecs::Entity>,
}''')

# 2. Заменяем все is_cursor_locked на проверку interaction_mode
replace_in_file('src/app.rs',
    '''if self.player.camera.is_cursor_locked {''',
    '''if self.player.interaction_mode == InteractionMode::Immersive {''')

# 3. Исправляем установку is_cursor_locked = false
replace_in_file('src/app.rs',
    '''self.player.camera.is_cursor_locked = false;''',
    '''self.player.interaction_mode = InteractionMode::Pointer;''')

print("\n✅ Все ошибки исправлены!")
