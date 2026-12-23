with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            window_pos: [transform.position[0], transform.position[1]],
                            window_size: [surface.width as f32, surface.height as f32],
                            border_thickness: border.config.thickness,
                            border_color: border.config.color,
                            corner_radius: border.config.corner_radius,
                            glow_color: glow.config.color,
                            glow_intensity: glow.config.intensity,
                            glow_radius: glow.config.radius,
                            time: border.time,
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            window_pos: [transform.position[0], transform.position[1]],
                            window_size: [surface.width as f32, surface.height as f32],
                            _pad1: [0.0; 2],
                            border_thickness: border.config.thickness,
                            _pad2: [0.0; 3],
                            border_color: border.config.color,
                            corner_radius: border.config.corner_radius,
                            _pad3: [0.0; 3],
                            glow_color: glow.config.color,
                            glow_intensity: glow.config.intensity,
                            glow_radius: glow.config.radius,
                            time: border.time,
                            _pad4: [0.0; 3],
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация ChromeUniforms в app.rs успешно обновлена!")
else:
    print("⚠️ Блок инициализации не найден. Проверь src/app.rs вручную.")

