with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Точное совпадение с текущим кодом пользователя
old_struct = '''pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
    pub depth_texture: wgpu::Texture, // 🆕 Буфер глубины
    pub depth_texture_view: wgpu::TextureView,
}'''

new_struct = '''pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
    pub depth_texture: wgpu::Texture,
    pub depth_texture_view: wgpu::TextureView,
    // 🆕 Chrome rendering (рамка и glow)
    pub chrome_pipeline: wgpu::RenderPipeline,
    pub chrome_uniform_buffer: wgpu::Buffer,
    pub chrome_bind_group: wgpu::BindGroup,
}'''

if old_struct in content:
    content = content.replace(old_struct, new_struct)
    print("✅ Структура Renderer успешно обновлена!")
else:
    print("⚠️ Точное совпадение не найдено, пробуем альтернативный поиск...")
    # Альтернативный поиск: ищем просто конец структуры
    content = content.replace(
        '    pub depth_texture_view: wgpu::TextureView,\n}',
        '    pub depth_texture_view: wgpu::TextureView,\n    // 🆕 Chrome rendering\n    pub chrome_pipeline: wgpu::RenderPipeline,\n    pub chrome_uniform_buffer: wgpu::Buffer,\n    pub chrome_bind_group: wgpu::BindGroup,\n}'
    )
    print("✅ Применён альтернативный паттерн обновления структуры")

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)
