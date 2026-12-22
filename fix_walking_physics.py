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

print("🔧 Исправляем физику ходьбы (строгая горизонталь XZ)...\n")

# 1. Исправляем update_physics в player.rs, чтобы движение при ходьбе было строго по XZ
old_physics = '''    /// Применяет физику и перемещение
    pub fn update_physics(&mut self, delta_time: f32) {
        let forward = self.camera.forward();
        let right = forward.cross(Vec3::Y).normalize();'''

new_physics = '''    /// Применяет физику и перемещение
    pub fn update_physics(&mut self, delta_time: f32) {
        // В режиме Walking движение должно быть строго по горизонтали (XZ плоскость)
        let mut forward = self.camera.forward();
        if self.movement_mode == MovementMode::Walking {
            forward.y = 0.0;
        }
        let forward = if forward.x != 0.0 || forward.z != 0.0 {
            forward.normalize()
        } else {
            forward
        };
        let right = forward.cross(Vec3::Y).normalize();'''

replace_in_file('src/player.rs', old_physics, new_physics)

# 2. Добавляем явный лог о стартовом режиме в App::new()
old_new = '''        player.settings.jump_force = config.player.jump_force;
        player.settings.gravity = config.player.gravity;
        
        Self {'''

new_new = '''        player.settings.jump_force = config.player.jump_force;
        player.settings.gravity = config.player.gravity;
        
        log::info!("🚶 Стартовый режим: Walking (строгая ходьба по полу, Space для прыжка)");
        log::info!("🎮 Нажми 'V' для полёта, 'Tab' для обычного курсора");
        
        Self {'''

replace_in_file('src/app.rs', old_new, new_new)

print("\n🎉 Физика ходьбы исправлена!")
print("📌 Теперь взгляд вверх/вниз не влияет на вертикальное перемещение при ходьбе")
