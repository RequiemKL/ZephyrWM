def fix_app():
    with open('src/app.rs', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 1. Исправляем импорт — убираем MovementMode
    content = content.replace(
        'use crate::player::{InteractionMode, MovementMode, Player};',
        'use crate::player::{InteractionMode, Player};'
    )
    
    # 2. Добавляем поле config в структуру App
    # Ищем структуру и добавляем поле после player
    old_struct = '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    test_window_entity: Option<hecs::Entity>,
}'''
    
    new_struct = '''pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: crate::config::Config,
    test_window_entity: Option<hecs::Entity>,
}'''
    
    if old_struct in content:
        content = content.replace(old_struct, new_struct)
        print("✅ Структура App обновлена (добавлено поле config)")
    else:
        print("⚠️ Структура App не найдена в ожидаемом формате")
        print("Попробуем альтернативный паттерн...")
        # Альтернатива — ищем просто player: Player и добавляем config после
        content = content.replace(
            '    player: Player,\n    test_window_entity',
            '    player: Player,\n    config: crate::config::Config,\n    test_window_entity'
        )
        print("✅ Применён альтернативный паттерн")
    
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)

fix_app()
