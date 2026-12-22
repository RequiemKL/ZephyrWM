import os

print("🔧 Исправляем логику ввода и добавляем настройку в конфиг...\n")

# ==========================================
# 1. Обновляем src/config.rs
# ==========================================
with open('src/config.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем поле в PlayerConfig
content = content.replace(
    'pub gravity: f32,\n}',
    'pub gravity: f32,\n    /// Разрешить движение (WASD) в режиме Pointer (обычный курсор)\n    pub allow_movement_in_pointer: bool,\n}'
)

# Добавляем в дефолтные значения
content = content.replace(
    'gravity: 9.8,\n        }',
    'gravity: 9.8,\n            allow_movement_in_pointer: true,\n        }'
)

# Добавляем в TOML-шаблон
content = content.replace(
    'gravity = 9.8\n\n[keybinds]',
    'gravity = 9.8\nallow_movement_in_pointer = true\n\n[keybinds]'
)

with open('src/config.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ src/config.rs обновлён (добавлен allow_movement_in_pointer)")

# ==========================================
# 2. Обновляем src/app.rs (логика обработки клавиш)
# ==========================================
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим блок обработки движения и заменяем его на правильный, с учётом конфига
old_movement_block = '''                // 🕹️ Обработка движения (работает в обоих режимах взаимодействия)
                if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }'''

new_movement_block = '''                // 🕹️ Обработка движения (зависит от настройки allow_movement_in_pointer)
                let can_move = self.player.interaction_mode == InteractionMode::Immersive 
                            || self.config.player.allow_movement_in_pointer;

                if can_move {
                    if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                    if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                    if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                    if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                    
                    // Разделяем управление для Walking и Flying
                    if self.player.movement_mode == MovementMode::Flying {
                        if parse_keycode(&kb.fly_up) == Some(key) { self.player.movement.fly_up = pressed; }
                        if parse_keycode(&kb.fly_down) == Some(key) { self.player.movement.fly_down = pressed; }
                    } else {
                        if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                        if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                    }
                }'''

if old_movement_block in content:
    content = content.replace(old_movement_block, new_movement_block)
    print("✅ src/app.rs обновлён (логика движения теперь управляется конфигом)")
else:
    print("⚠️ Блок движения не найден в точности. Проверяем альтернативу...")
    # Альтернативный поиск, если предыдущие скрипты немного изменили форматирование
    content = content.replace(
        'if self.player.interaction_mode == InteractionMode::Immersive {\n                    if parse_keycode(&kb.forward)',
        'let can_move = self.player.interaction_mode == InteractionMode::Immersive || self.config.player.allow_movement_in_pointer;\n                if can_move {\n                    if parse_keycode(&kb.forward)'
    )
    # Добавляем обработку fly_up/down
    content = content.replace(
        'if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }\n                }',
        '''if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                    
                    // Управление полётом
                    if parse_keycode(&kb.fly_up) == Some(key) { self.player.movement.fly_up = pressed; }
                    if parse_keycode(&kb.fly_down) == Some(key) { self.player.movement.fly_down = pressed; }
                }'''
    )
    print("✅ src/app.rs обновлён (альтернативный паттерн)")

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n🎉 Готово! Теперь WASD работает в Pointer-режиме по умолчанию, но это можно отключить в конфиге.")
