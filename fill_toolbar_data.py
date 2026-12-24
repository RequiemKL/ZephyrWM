print("🔧 Заполняем toolbar данные из ECS в app.rs...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Добавляем функцию compute_toolbar_layout перед impl ApplicationHandler
compute_fn = '''
/// Вычисляет layout toolbar для рендеринга
fn compute_toolbar_layout(toolbar: &crate::toolbar::Toolbar, aspect: f32) -> (ToolbarUniform, [ToolbarItemUniform; 16], f32) {
    let mut toolbar_uniform = ToolbarUniform {
        position: [0.0; 2],
        size: [0.0; 2],
        background_color: toolbar.style.background_color,
        visible: if toolbar.visible { 1.0 } else { 0.0 },
        _pad1: [0.0; 3],
    };
    
    // Нормализуем размер toolbar к UV-координатам (0..1)
    // Предполагаем высоту окна ~720px для нормализации
    let toolbar_size_uv = toolbar.size / 720.0;
    
    // Вычисляем позицию toolbar на окне
    match toolbar.position {
        crate::toolbar::ToolbarPosition::Top => {
            toolbar_uniform.position = [0.0, 1.0 - toolbar_size_uv];
            toolbar_uniform.size = [1.0, toolbar_size_uv];
        }
        crate::toolbar::ToolbarPosition::Bottom => {
            toolbar_uniform.position = [0.0, 0.0];
            toolbar_uniform.size = [1.0, toolbar_size_uv];
        }
        crate::toolbar::ToolbarPosition::Left => {
            toolbar_uniform.position = [0.0, 0.0];
            toolbar_uniform.size = [toolbar_size_uv * aspect, 1.0];
        }
        crate::toolbar::ToolbarPosition::Right => {
            toolbar_uniform.position = [1.0 - toolbar_size_uv * aspect, 0.0];
            toolbar_uniform.size = [toolbar_size_uv * aspect, 1.0];
        }
    }
    
    // Вычисляем позиции items
    let mut items = [ToolbarItemUniform {
        position: [0.0; 2],
        size: [0.0; 2],
        color: [0.0; 4],
        item_type: 0.0,
        shape: 0.0,
        _pad: [0.0; 2],
    }; 16];
    
    let mut items_count = 0;
    let mut cur_x = 0.0;
    
    // Размер кнопки = высота toolbar (чтобы была квадратной)
    let button_size = toolbar_size_uv;
    
    for item in &toolbar.items {
        if items_count >= 16 {
            break;
        }
        
        match item {
            crate::toolbar::ToolbarItem::SdfButton { shape, color, action, offset_x, offset_y, .. } => {
                let shape_val = match shape.as_str() {
                    "circle_with_cross" => 0.0,
                    "circle" => 1.0,
                    "square" => 2.0,
                    _ => 0.0,
                };
                
                items[items_count] = ToolbarItemUniform {
                    position: [cur_x + offset_x, offset_y],
                    size: [button_size * aspect, button_size], // Квадратная кнопка с учётом aspect
                    color: *color,
                    item_type: 0.0, // SDF_BUTTON
                    shape: shape_val,
                    _pad: [0.0; 2],
                };
                
                items_count += 1;
                cur_x += button_size * aspect + 0.01; // Кнопка + gap
            }
            crate::toolbar::ToolbarItem::Spacer { size } => {
                cur_x += size / 720.0; // Нормализуем spacer
            }
            crate::toolbar::ToolbarItem::Separator { color, offset_x, offset_y } => {
                items[items_count] = ToolbarItemUniform {
                    position: [cur_x + offset_x, offset_y],
                    size: [0.002 * aspect, toolbar_size_uv], // Тонкая линия
                    color: color.unwrap_or([0.5, 0.5, 0.5, 1.0]),
                    item_type: 3.0, // SEPARATOR
                    shape: 0.0,
                    _pad: [0.0; 2],
                };
                
                items_count += 1;
                cur_x += 0.002 * aspect + 0.01;
            }
            crate::toolbar::ToolbarItem::Text { .. } => {
                // Пока пропускаем текст (нет шрифтов)
                // В будущем добавим рендеринг через glyphon
            }
        }
    }
    
    (toolbar_uniform, items, items_count as f32)
}

'''

# Вставляем функцию перед impl ApplicationHandler
if 'fn compute_toolbar_layout' not in content:
    content = content.replace(
        'impl ApplicationHandler for App {',
        compute_fn + 'impl ApplicationHandler for App {'
    )
    print("✅ Добавлена функция compute_toolbar_layout")

# 2. Обновляем query в RedrawRequested — добавляем &Vec<Toolbar>
old_query = 'if let Ok((transform, surface, border, _glow)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect)>(entity) {'
new_query = 'if let Ok((transform, surface, border, _glow, toolbars)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect, &Vec<crate::toolbar::Toolbar>)>(entity) {'

if old_query in content:
    content = content.replace(old_query, new_query)
    print("✅ Query обновлён (добавлен &Vec<Toolbar>)")

# 3. Обновляем инициализацию ChromeUniforms — вычисляем toolbar layout
old_init = '''                        let chrome_uniforms = ChromeUniforms {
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

new_init = '''                        // 🆕 Вычисляем toolbar layout из ECS
                        let (toolbar_uniform, toolbar_items, toolbar_items_count) = if !toolbars.is_empty() {
                            compute_toolbar_layout(&toolbars[0], aspect)
                        } else {
                            (ToolbarUniform {
                                position: [0.0, 0.0],
                                size: [0.0, 0.0],
                                background_color: [0.0, 0.0, 0.0, 0.0],
                                visible: 0.0,
                                _pad1: [0.0; 3],
                            }, [ToolbarItemUniform {
                                position: [0.0, 0.0],
                                size: [0.0, 0.0],
                                color: [0.0, 0.0, 0.0, 0.0],
                                item_type: 0.0,
                                shape: 0.0,
                                _pad: [0.0; 2],
                            }; 16], 0.0)
                        };
                        
                        let chrome_uniforms = ChromeUniforms {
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
                            toolbar: toolbar_uniform,
                            toolbar_items,
                            toolbar_items_count,
                            _pad_final: [0.0; 3],
                        };'''

if old_init in content:
    content = content.replace(old_init, new_init)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Инициализация ChromeUniforms обновлена (вычисляется toolbar layout)")
else:
    print("⚠️ Блок инициализации не найден, проверь вручную")

print("\n🎉 Toolbar данные теперь вычисляются из ECS и передаются в шейдер!")
