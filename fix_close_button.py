print("🔧 Убираю красный круг, оптимизирую крестик под размер toolbar...\n")

# 1. Обновляем шейдер — убираем круг, оставляем только крестик
with open('src/shaders/chrome.wgsl', 'r', encoding='utf-8') as f:
    content = f.read()

# Заменяем логику для shape == 0 (circle_with_cross)
old_button_logic = '''                if (item_type == 0) { // SDF_BUTTON
                    if (shape == 0) { // circle_with_cross
                        if (circle_sdf(item_uv, center, 0.4) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                            if (cross_sdf(item_uv, center, 0.3, 0.05) < 0.0) {
                                color = vec4<f32>(1.0, 1.0, 1.0, 1.0);
                            }
                        }
                    } else if (shape == 1) { // circle'''

new_button_logic = '''                if (item_type == 0) { // SDF_BUTTON
                    if (shape == 0) { // cross_only (без круга)
                        // Рисуем только крестик, оптимизированный под размер toolbar
                        if (cross_sdf(item_uv, center, 0.35, 0.04) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    } else if (shape == 1) { // circle'''

if old_button_logic in content:
    content = content.replace(old_button_logic, new_button_logic)
    with open('src/shaders/chrome.wgsl', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Шейдер обновлён: убран круг, оставлен только крестик")

# 2. Обновляем app.rs — уменьшаем размер кнопки до 80% от высоты toolbar
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим и заменяем размер кнопки
old_button_size = 'size: [button_size * aspect, button_size, 0.0, 0.0],'
new_button_size = 'size: [button_size * aspect * 0.8, button_size * 0.8, 0.0, 0.0],'

if old_button_size in content:
    content = content.replace(old_button_size, new_button_size)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлён: размер кнопки уменьшен до 80% от высоты toolbar")

print("\n🎉 Крестик теперь чистый (без красного круга) и вписывается в toolbar!")
