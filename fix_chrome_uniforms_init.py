print("🔧 Добавляем недостающие поля в инициализацию ChromeUniforms...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

old_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.008,     // Очень тонкая, элегантная рамка
                            corner_radius: 0.06,         // Мягкие скругления
                            glow_radius: 0.04,           // Компактное свечение
                            aspect_ratio: aspect,        
                            border_color: [0.5, 0.6, 0.9, 1.0],  // Светлый неон
                            header_color: [0.1, 0.1, 0.15, 0.9], // Глубокий темный цвет для шапки
                            glow_color: [0.4, 0.5, 1.0, 1.0],    
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };'''

new_init = '''                        let chrome_uniforms = ChromeUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            border_thickness: 0.008,
                            corner_radius: 0.06,
                            glow_radius: 0.04,
                            aspect_ratio: aspect,
                            border_color: [0.5, 0.6, 0.9, 1.0],
                            header_color: [0.1, 0.1, 0.15, 0.9],
                            glow_color: [0.4, 0.5, 1.0, 1.0],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                            // 🆕 Toolbar (пока пустой — заполним в следующем шаге)
                            toolbar: ToolbarUniform {
                                position: [0.0, 0.0],
                                size: [0.0, 0.0],
                                background_color: [0.0, 0.0, 0.0, 0.0],
                                visible: 0.0,
                                _pad1: [0.0; 3],
                            },
                            toolbar_items: [ToolbarItemUniform {
                                position: [0.0, 0.0],
                                size: [0.0, 0.0],
                                color: [0.0, 0.0, 0.0, 0.0],
                                item_type: 0.0,
                                shape: 0.0,
                                _pad: [0.0; 2],
                            }; 16],
                            toolbar_items_count: 0.0,
                            _pad_final: [0.0; 3],
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация ChromeUniforms обновлена (добавлены toolbar поля)")
else:
    print("⚠️ Блок инициализации не найден, проверь вручную")

print("\n🎉 Теперь код должен скомпилироваться!")
