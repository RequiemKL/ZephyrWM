print("🔧 Исправляем ВСЕ оставшиеся старые имена полей в app.rs...\n")

with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Исправляем инициализацию массива items в compute_toolbar_layout
content = content.replace(
    '''                    item_type: 0.0,
                    shape: 0.0,
                    _pad: [0.0; 2],''',
    '''                    item_type_and_shape: [0.0; 4],'''
)

# 2. Исправляем тип возвращаемого значения в else-ветке (должен быть f32, а не [0.0; 4])
content = content.replace(
    '''                            }; 16], [0.0; 4])''',
    '''                            }; 16], 0.0)'''
)

# 3. Исправляем инициализацию ChromeUniforms
content = content.replace(
    '''                            toolbar_items_count,
                            _pad_final: [0.0; 3],''',
    '''                            toolbar_items_count_and_pad: [toolbar_items_count, 0.0, 0.0, 0.0],'''
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Все старые имена полей заменены на новые [f32; 4] версии")
print("✅ Тип возвращаемого значения исправлен на f32")
