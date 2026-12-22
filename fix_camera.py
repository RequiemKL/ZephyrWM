import sys

def replace_in_file(filepath, old_str, new_str):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if old_str in content:
            content = content.replace(old_str, new_str)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Успешно обновлено: {filepath}")
            return True
        else:
            print(f"⚠️ Строка не найдена в {filepath} (возможно, уже исправлено)")
            return False
    except Exception as e:
        print(f"❌ Ошибка при обработке {filepath}: {e}")
        return False

print("🔧 Применяем точечные исправления для 3D-камеры...\n")

# 1. Исправляем математику: меняем look_at_rh на look_at_lh (Left-Handed, как любит wgpu/Vulkan)
# и исправляем знаки, чтобы Z был положительным и попадал в диапазон 0.0..1.0
replace_in_file('src/math.rs', 
    '''    pub fn look_at_rh(eye: Vec3, center: Vec3, up: Vec3) -> Self {
        let f = (center - eye).normalize();
        let s = f.cross(up).normalize();
        let u = s.cross(f);

        Self {
            cols: [
                [s.x, u.x, -f.x, 0.0],
                [s.y, u.y, -f.y, 0.0],
                [s.z, u.z, -f.z, 0.0],
                [-s.dot(eye), -u.dot(eye), f.dot(eye), 1.0],
            ],
        }
    }''',
    '''    pub fn look_at_lh(eye: Vec3, center: Vec3, up: Vec3) -> Self {
        let f = (center - eye).normalize();
        let s = f.cross(up).normalize();
        let u = s.cross(f);

        Self {
            cols: [
                [s.x, u.x, f.x, 0.0],
                [s.y, u.y, f.y, 0.0],
                [s.z, u.z, f.z, 0.0],
                [-s.dot(eye), -u.dot(eye), -f.dot(eye), 1.0],
            ],
        }
    }''')

# 2. Приближаем камеру и меняем вызов функции
replace_in_file('src/components/camera.rs',
    'position: Vec3::new(0.0, 0.0, 3.0)',
    'position: Vec3::new(0.0, 0.0, 0.5)') # Теперь камера в 0.5 от объекта, Z попадет в 0.0..1.0

replace_in_file('src/components/camera.rs',
    'Mat4::look_at_rh',
    'Mat4::look_at_lh')

# 3. Убираем unused import в renderer.rs
replace_in_file('src/renderer.rs',
    'use crate::math::Mat4;\n',
    '')

# 4. Делаем масштаб окна надежным для видимости (0.8x0.8 мировых единиц)
replace_in_file('src/app.rs',
    'let surface = WindowSurface::new(2.0 as u32, 1.5 as u32, "Тестовое 3D окно");',
    'let surface = WindowSurface::new(1, 1, "Тестовое 3D окно");')

replace_in_file('src/app.rs',
    'model_scale: [surface.width as f32, surface.height as f32],',
    'model_scale: [0.8, 0.8], // Фиксированный масштаб для надежной видимости в NDC')

print("\n🎉 Все точечные правки применены! Теперь можно делать git commit.")
