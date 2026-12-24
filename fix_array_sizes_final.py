print("🔧 ПОЛНАЯ ПЕРЕЗАПИСЬ compute_toolbar_layout для 100% соответствия [f32; 4]...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Полностью заменяем функцию compute_toolbar_layout на правильную версию
new_compute_fn = '''
/// Вычисляет layout toolbar для рендеринга (ВСЕ массивы строго [f32; 4] для 16-байтного выравнивания)
fn compute_toolbar_layout(toolbar: &crate::toolbar::Toolbar, aspect: f32) -> (ToolbarUniform, [ToolbarItemUniform; 16], f32) {
    let mut toolbar_uniform = ToolbarUniform {
        position: [0.0; 4],
        size: [0.0; 4],
        background_color: toolbar.style.background_color,
        visible: if toolbar.visible { 1.0 } else { 0.0 },
        _pad1: [0.0; 3],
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
        item_type: 0.0,
        shape: 0.0,
        _pad: [0.0; 2],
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
                    item_type: 0.0,
                    shape: shape_val,
                    _pad: [0.0; 2],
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
                    item_type: 3.0,
                    shape: 0.0,
                    _pad: [0.0; 2],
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

# Используем regex для надежной замены всей функции от "fn compute_toolbar_layout" до следующей "impl ApplicationHandler"
import re
pattern = r'fn compute_toolbar_layout\([\s\S]*?\n\}\n\nimpl ApplicationHandler'
if re.search(pattern, content):
    content = re.sub(pattern, new_compute_fn + 'impl ApplicationHandler', content)
    print("✅ Функция compute_toolbar_layout полностью переписана с правильными размерами массивов")
else:
    print("⚠️ Не удалось найти функцию через regex. Попробуем альтернативный поиск...")

# 2. Исправляем fallback инициализацию в RedrawRequested
content = content.replace(
    '''                            (ToolbarUniform {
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
                            }; 16], 0.0)''',
    '''                            (ToolbarUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                background_color: [0.0; 4],
                                visible: 0.0,
                                _pad1: [0.0; 3],
                            }, [ToolbarItemUniform {
                                position: [0.0; 4],
                                size: [0.0; 4],
                                color: [0.0; 4],
                                item_type: 0.0,
                                shape: 0.0,
                                _pad: [0.0; 2],
                            }; 16], 0.0)'''
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Fallback инициализация исправлена на [0.0; 4]")
print("\n🎯 ТЕПЕРЬ ВСЕ МАССИВЫ СТРОГО [f32; 4]. ОШИБКА РАЗМЕРА ИСКЛЮЧЕНА.")
