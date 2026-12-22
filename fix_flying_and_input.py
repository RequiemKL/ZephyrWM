def replace_in_file(filepath, old_str, new_str):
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

print("🔧 Исправляем полёт, гравитацию и ввод текста...\n")

# 1. Обновляем конфиг — добавляем fly_up и fly_down
replace_in_file('src/config.rs',
    '''    pub jump: String,
    pub crouch: String,
}''',
    '''    pub jump: String,
    pub crouch: String,
    pub fly_up: String,
    pub fly_down: String,
}''')

replace_in_file('src/config.rs',
    '''jump = "Space"
crouch = "LeftCtrl"
"#;''',
    '''jump = "Space"
crouch = "LeftCtrl"
fly_up = "Space"
fly_down = "LeftShift"
"#;''')

replace_in_file('src/config.rs',
    '''                jump: "Space".to_string(),
                crouch: "LeftCtrl".to_string(),
            },''',
    '''                jump: "Space".to_string(),
                crouch: "LeftCtrl".to_string(),
                fly_up: "Space".to_string(),
                fly_down: "LeftShift".to_string(),
            },''')

# 2. Добавляем LeftShift в parse_keycode
replace_in_file('src/config.rs',
    '''        "LEFTCTRL" => Some(KeyCode::ControlLeft),''',
    '''        "LEFTCTRL" => Some(KeyCode::ControlLeft),
        "LEFTSHIFT" => Some(KeyCode::ShiftLeft),''')

# 3. Обновляем MovementInput — добавляем fly_up и fly_down
replace_in_file('src/player.rs',
    '''pub struct MovementInput {
    pub forward: bool,
    pub backward: bool,
    pub left: bool,
    pub right: bool,
    pub jump: bool,
    pub crouch: bool,
}''',
    '''pub struct MovementInput {
    pub forward: bool,
    pub backward: bool,
    pub left: bool,
    pub right: bool,
    pub jump: bool,      // Space в Walking
    pub crouch: bool,    // LeftCtrl в Walking
    pub fly_up: bool,    // Space в Flying
    pub fly_down: bool,  // LeftShift в Flying
}''')

# 4. Обновляем update_physics — разделяем логику Walking и Flying
old_physics_flying = '''        // Вертикальная физика
        match self.movement_mode {
            MovementMode::Flying => {
                if self.movement.jump {
                    self.camera.position = self.camera.position + Vec3::Y * speed * delta_time;
                }
                if self.movement.crouch {
                    self.camera.position = self.camera.position + Vec3::Y * (-speed * delta_time);
                }
            }''',
            
new_physics_flying = '''        // Вертикальная физика
        match self.movement_mode {
            MovementMode::Flying => {
                if self.movement.fly_up {
                    self.camera.position = self.camera.position + Vec3::Y * speed * delta_time;
                }
                if self.movement.fly_down {
                    self.camera.position = self.camera.position + Vec3::Y * (-speed * delta_time);
                }
            }'''

replace_in_file('src/player.rs', old_physics_flying, new_physics_flying)

# 5. Обновляем app.rs — WASD работает ТОЛЬКО в Immersive-режиме
old_movement = '''                // 🕹️ Обработка движения (работает в обоих режимах)
                match key {
                    KeyCode::KeyW => self.player.movement.forward = pressed,
                    KeyCode::KeyS => self.player.movement.backward = pressed,
                    KeyCode::KeyA => self.player.movement.left = pressed,
                    KeyCode::KeyD => self.player.movement.right = pressed,
                    KeyCode::Space => self.player.movement.jump = pressed,
                    KeyCode::ControlLeft => self.player.movement.crouch = pressed,
                    _ => {}
                }''',

new_movement = '''                // 🕹️ Обработка движения (ТОЛЬКО в Immersive-режиме, чтобы не конфликтовать с вводом текста)
                if self.player.interaction_mode == InteractionMode::Immersive {
                    if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                    if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                    if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                    if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                    if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                    if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                    if parse_keycode(&kb.fly_up) == Some(key) { self.player.movement.fly_up = pressed; }
                    if parse_keycode(&kb.fly_down) == Some(key) { self.player.movement.fly_down = pressed; }
                }'''

replace_in_file('src/app.rs', old_movement, new_movement)

# 6. При переключении на Walking — проверяем высоту и включаем гравитацию если нужно
old_toggle_flying = '''                    if parse_keycode(&kb.toggle_flying) == Some(key) {
                        self.player.movement_mode = match self.player.movement_mode {
                            MovementMode::Walking => {
                                info!("🕊️ Режим: Flying (полёт)");
                                MovementMode::Flying
                            }
                            MovementMode::Flying => {
                                info!("🚶 Режим: Walking (ходьба с гравитацией)");
                                MovementMode::Walking
                            }
                        };
                    }''',

new_toggle_flying = '''                    if parse_keycode(&kb.toggle_flying) == Some(key) {
                        self.player.movement_mode = match self.player.movement_mode {
                            MovementMode::Walking => {
                                info!("🕊️ Режим: Flying (полёт)");
                                MovementMode::Flying
                            }
                            MovementMode::Flying => {
                                info!("🚶 Режим: Walking (ходьба с гравитацией)");
                                // Проверяем высоту и включаем гравитацию если нужно
                                const GROUND_LEVEL: f32 = 1.6;
                                if self.player.camera.position.y > GROUND_LEVEL {
                                    self.player.is_on_ground = false;
                                    self.player.velocity.y = 0.0;
                                    info!("⬇️ Гравитация активирована (высота: {:.1}м)", self.player.camera.position.y);
                                } else {
                                    self.player.is_on_ground = true;
                                }
                                MovementMode::Walking
                            }
                        };
                    }'''

replace_in_file('src/app.rs', old_toggle_flying, new_toggle_flying)

print("\n🎉 Все исправления применены!")
print("🎮 WASD работает ТОЛЬКО в Immersive-режиме (нет конфликтов с вводом текста)")
print("🕊️ В Flying: Space = вверх, LeftShift = вниз")
print("🚶 В Walking: Space = прыжок, LeftCtrl = присед")
print("⬇️ При переключении на Walking с высоты — включается гравитация")
