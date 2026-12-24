import re

print("🔧 ПОЛНАЯ ПЕРЕЗАПИСЬ проблемных блоков в app.rs через Regex...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Полностью заменяем функцию compute_toolbar_layout
new_compute_fn = '''
/// Вычисляет layout toolbar для рендеринга (ВСЕ массивы строго [f32; 4] для 16-байтного выравнивания)
fn compute_toolbar_layout(toolbar: &crate::toolbar::Toolbar, aspect: f32) -> (ToolbarUniform, [ToolbarItemUniform; 16], f32) {
    let mut toolbar_uniform = ToolbarUniform {
        position: [0.0; 4],
        size: [0.0; 4],
        background_color: toolbar.style.background_color,
        visible_and_pad: [if toolbar.visible { 1.0 } else { 0.0 }, 0.0, 0.0, 0.0],
    };
    
    let toolbar_size_uv = toolbar.size / 720.0;
    
    match toolbar.position {
        crate::toolbar::ToolbarPosition::Top => {
            toolbar_uniform.position = [0.0, 1.0 - toolbar_size_uv, 0.0, 0.0];
            toolbar_uniform.size = [1.0, toolbar_size_uv, 0.0, 0.0];
        }
        crate::toolbar::ToolbarPosition::Bottom => {
            toolbar_uniform.position = [0.0, 0.0, 0.0, 0.0];
            toolbar_uniform.size = [1.0, toolbar_size_uv, 0.0, 0.0];
        }
        crate::toolbar::ToolbarPosition::Left => {
            toolbar_uniform.position = [0.0, 0.0, 0.0, 0.0];
            toolbar_uniform.size = [toolbar_size_uv * aspect, 1.0, 0.0, 0.0];
        }
        crate::toolbar::ToolbarPosition::Right => {
            toolbar_uniform.position = [1.0 - toolbar_size_uv * aspect, 0.0, 0.0, 0.0];
            toolbar_uniform.size = [toolbar_size_uv * aspect, 1.0, 0.0, 0.0];
        }
    }
    
    let mut items = [ToolbarItemUniform {
        position: [0.0; 4],
        size: [0.0; 4],
        color: [0.0; 4],
        item_type_and_shape: [0.0; 4],
    }; 16];
    
    let mut items_count = 0;
    let mut cur_x = 0.0;
    let button_size = toolbar_size_uv;
    
    for item in &toolbar.items {
        if items_count >= 16 { break; }
        
        match item {
            crate::toolbar::ToolbarItem::SdfButton { shape, color, action: _, offset_x, offset_y, .. } => {
                let offset_x = *offset_x;
                let offset_y = *offset_y;
                let shape_val = match shape.as_str() {
                    "circle_with_cross" => 0.0,
                    "circle" => 1.0,
                    "square" => 2.0,
                    _ => 0.0,
                };
                
                items[items_count] = ToolbarItemUniform {
                    position: [cur_x + offset_x, offset_y, 0.0, 0.0],
                    size: [button_size * aspect, button_size, 0.0, 0.0],
                    color: *color,
                    item_type_and_shape: [0.0, shape_val, 0.0, 0.0],
                };
                items_count += 1;
                cur_x += button_size * aspect + 0.01;
            }
            crate::toolbar::ToolbarItem::Spacer { size } => {
                cur_x += size / 720.0;
            }
            crate::toolbar::ToolbarItem::Separator { color, offset_x, offset_y } => {
                let offset_x = *offset_x;
                let offset_y = *offset_y;
                items[items_count] = ToolbarItemUniform {
                    position: [cur_x + offset_x, offset_y, 0.0, 0.0],
                    size: [0.002 * aspect, toolbar_size_uv, 0.0, 0.0],
                    color: color.unwrap_or([0.5, 0.5, 0.5, 1.0]),
                    item_type_and_shape: [3.0, 0.0, 0.0, 0.0],
                };
                items_count += 1;
                cur_x += 0.002 * aspect + 0.01;
            }
            crate::toolbar::ToolbarItem::Text { .. } => {
                // Пока пропускаем текст
            }
        }
    }
    
    (toolbar_uniform, items, items_count as f32)
}

'''

# Находим и заменяем функцию целиком
pattern = r'fn compute_toolbar_layout\([\s\S]*?\n\}\n\nimpl ApplicationHandler'
if re.search(pattern, content):
    content = re.sub(pattern, new_compute_fn + 'impl ApplicationHandler', content)
    print("✅ Функция compute_toolbar_layout полностью переписана")
else:
    print("⚠️ Не удалось найти функцию через regex")

# 2. Полностью заменяем блок инициализации ChromeUniforms
old_init_pattern = r'let \(toolbar_uniform, toolbar_items, toolbar_items_count\) = if !toolbars\.is_empty\(\) \{[\s\S]*?\};\s+let chrome_uniforms = ChromeUniforms \{[\s\S]*?\};'

new_init = '''                        let (toolbar_uniform, toolbar_items, toolbar_items_count) = if !toolbars.is_empty() {
                            compute_toolbar_layout(&toolbars[0], aspect)
                        } else {
                            (ToolbarUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                background_color: [0.0; 4],
                                visible_and_pad: [0.0; 4],
                            }, [ToolbarItemUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                color: [0.0; 4],
                                item_type_and_shape: [0.0; 4],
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
                            toolbar_items_count_and_pad: [toolbar_items_count, 0.0, 0.0, 0.0],
                        };'''

if re.search(old_init_pattern, content):
    content = re.sub(old_init_pattern, new_init, content)
    print("✅ Блок инициализации ChromeUniforms полностью переписан")
else:
    print("⚠️ Не удалось найти блок инициализации через regex")

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n🎯 ВСЕ ПРОБЛЕМНЫЕ БЛОКИ ПЕРЕПИСАНЫ ЦЕЛИКОМ. Старых полей больше не существует.")
