def replace_in_file(filepath, old_str, new_str):
    """Точечная замена строки"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if old_str in content:
        content = content.replace(old_str, new_str)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Точечно обновлено: {filepath}")
        return True
    else:
        print(f"⚠️ Строка не найдена в {filepath}")
        return False

print("🔧 Отключаем backface culling (для 2D-окон не нужен)...\n")

# Отключаем cull_mode, оставляем depth test
replace_in_file('src/renderer.rs',
    '''            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: Some(wgpu::Face::Back), // 🆕 Backface Culling!
                polygon_mode: wgpu::PolygonMode::Fill,
                ..Default::default()
            },''',
    '''            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None, // 🆕 Отключаем для 2D-окон (winding order инвертируется в LH проекции)
                polygon_mode: wgpu::PolygonMode::Fill,
                ..Default::default()
            },''')

print("\n✅ Backface culling отключён")
print("📦 Depth test остаётся активным — окна корректно перекрывают друг друга")
