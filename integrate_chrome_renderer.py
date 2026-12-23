import os

print("🔧 Интегрируем chrome в renderer...\n")

# 1. Обновляем renderer.rs — добавляем chrome pipeline
with open('src/renderer.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем импорты chrome
content = content.replace(
    'use crate::math::Mat4;',
    'use crate::chrome::{WindowBorder, GlowEffect};\nuse crate::math::Mat4;'
)

# Добавляем chrome uniform и pipeline в структуру Renderer
content = content.replace(
    '''pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
    pub depth_texture: wgpu::Texture,
    pub depth_texture_view: wgpu::TextureView,
}''',
    '''pub struct Renderer {
    pub surface: wgpu::Surface<'static>,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub config: wgpu::SurfaceConfiguration,
    pub render_pipeline: wgpu::RenderPipeline,
    pub uniform_buffer: wgpu::Buffer,
    pub bind_group: wgpu::BindGroup,
    pub depth_texture: wgpu::Texture,
    pub depth_texture_view: wgpu::TextureView,
    // 🆕 Chrome rendering
    pub chrome_pipeline: wgpu::RenderPipeline,
    pub chrome_uniform_buffer: wgpu::Buffer,
    pub chrome_bind_group: wgpu::BindGroup,
}'''
)

# Добавляем ChromeUniforms структуру
content = content.replace(
    '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct WindowUniforms {''',
    '''#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct ChromeUniforms {
    pub window_pos: [f32; 2],
    pub window_size: [f32; 2],
    pub border_thickness: f32,
    pub border_color: [f32; 4],
    pub corner_radius: f32,
    pub glow_color: [f32; 4],
    pub glow_intensity: f32,
    pub glow_radius: f32,
    pub time: f32,
}

#[repr(C)]
#[derive(Copy, Clone, Debug, bytemuck::Pod, bytemuck::Zeroable)]
pub struct WindowUniforms {'''
)

# Добавляем создание chrome pipeline после основного pipeline
content = content.replace(
    '''        info!("🔧 Render Pipeline создан");

        let uniform_buffer = device.create_buffer''',
    '''        info!("🔧 Render Pipeline создан");

        // 🆕 Создаём Chrome Pipeline
        let chrome_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Chrome Shader"),
            source: wgpu::ShaderSource::Wgsl(std::borrow::Cow::Borrowed(include_str!("shaders/chrome.wgsl"))),
        });

        let chrome_pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("Chrome Render Pipeline"),
            layout: None,
            vertex: wgpu::VertexState {
                module: &chrome_shader,
                entry_point: "vs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            fragment: Some(wgpu::FragmentState {
                module: &chrome_shader,
                entry_point: "fs_main",
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format: config.format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                polygon_mode: wgpu::PolygonMode::Fill,
                ..Default::default()
            },
            depth_stencil: None, // Chrome рендерится поверх всего
            multisample: wgpu::MultisampleState::default(),
            multiview: None,
            cache: None,
        });
        info!("🎨 Chrome Pipeline создан");

        let chrome_uniform_buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("Chrome Uniforms Buffer"),
            size: std::mem::size_of::<ChromeUniforms>() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });

        let chrome_bind_group_layout = chrome_pipeline.get_bind_group_layout(0);
        let chrome_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("Chrome Bind Group"),
            layout: &chrome_bind_group_layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: chrome_uniform_buffer.as_entire_binding(),
            }],
        });

        let uniform_buffer = device.create_buffer'''
)

# Обновляем Self { ... }
content = content.replace(
    '''        Self { 
            surface, 
            device, 
            queue, 
            config, 
            render_pipeline, 
            uniform_buffer, 
            bind_group,
            depth_texture,
            depth_texture_view,
        }
    }''',
    '''        Self { 
            surface, 
            device, 
            queue, 
            config, 
            render_pipeline, 
            uniform_buffer, 
            bind_group,
            depth_texture,
            depth_texture_view,
            chrome_pipeline,
            chrome_uniform_buffer,
            chrome_bind_group,
        }
    }'''
)

# Добавляем метод update_chrome_uniforms
content = content.replace(
    '''    pub fn update_window_uniforms(&mut self, uniforms: WindowUniforms) {
        self.queue.write_buffer(&self.uniform_buffer, 0, bytemuck::bytes_of(&uniforms));
    }''',
    '''    pub fn update_window_uniforms(&mut self, uniforms: WindowUniforms) {
        self.queue.write_buffer(&self.uniform_buffer, 0, bytemuck::bytes_of(&uniforms));
    }

    pub fn update_chrome_uniforms(&mut self, uniforms: ChromeUniforms) {
        self.queue.write_buffer(&self.chrome_uniform_buffer, 0, bytemuck::bytes_of(&uniforms));
    }'''
)

# Добавляем chrome render pass в метод render
content = content.replace(
    '''            render_pass.set_pipeline(&self.render_pipeline);
            render_pass.set_bind_group(0, &self.bind_group, &[]);
            render_pass.draw(0..6, 0..1);
        }
        
        self.queue.submit(std::iter::once(encoder.finish()));''',
    '''            render_pass.set_pipeline(&self.render_pipeline);
            render_pass.set_bind_group(0, &self.bind_group, &[]);
            render_pass.draw(0..6, 0..1);
        }

        // 🆕 Chrome render pass (поверх окна)
        {
            let mut chrome_pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("Chrome Render Pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Load, // Загружаем существующий контент
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,
                occlusion_query_set: None,
                timestamp_writes: None,
            });

            chrome_pass.set_pipeline(&self.chrome_pipeline);
            chrome_pass.set_bind_group(0, &self.chrome_bind_group, &[]);
            chrome_pass.draw(0..6, 0..1);
        }
        
        self.queue.submit(std::iter::once(encoder.finish()));'''
)

with open('src/renderer.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Renderer обновлён (добавлен chrome pipeline)")

# 2. Обновляем app.rs — добавляем chrome компоненты и обновление
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем импорты chrome
content = content.replace(
    'use crate::components::{Transform, WindowSurface};',
    'use crate::chrome::{BorderConfig, GlowConfig, WindowBorder, GlowEffect};\nuse crate::components::{Transform, WindowSurface};'
)

# Добавляем ChromeUniforms импорт
content = content.replace(
    'use crate::renderer::{Renderer, WindowUniforms};',
    'use crate::renderer::{ChromeUniforms, Renderer, WindowUniforms};'
)

# Обновляем создание ECS сущности — добавляем chrome компоненты
content = content.replace(
    '''            let transform = Transform::new(0.0, 0.0, 0.0);
            let surface = WindowSurface::new(1, 1, "Тестовое 3D окно");
            
            let entity = self.world.spawn((transform.clone(), surface.clone()));''',
    '''            let transform = Transform::new(0.0, 0.0, 0.0);
            let surface = WindowSurface::new(1, 1, "Тестовое 3D окно");
            
            // 🆕 Добавляем chrome компоненты
            let border = WindowBorder::new(BorderConfig {
                thickness: 0.05,
                color: [0.4, 0.4, 0.9, 1.0], // Синяя рамка
                corner_radius: 0.1,
                animated: true,
                animation_speed: 2.0,
            });
            
            let glow = GlowEffect::new(GlowConfig {
                enabled: true,
                color: [0.6, 0.3, 0.9, 1.0], // Фиолетовый glow
                intensity: 0.8,
                radius: 0.2,
            });
            
            let entity = self.world.spawn((transform.clone(), surface.clone(), border, glow));'''
)

# Обновляем RedrawRequested — добавляем chrome uniforms и обновление анимации
content = content.replace(
    '''                    if let Ok((transform, surface)) = self.world.query_one_mut::<(&Transform, &WindowSurface)>(entity) {
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        let projection = self.player.projection_matrix(aspect);
                        
                        let uniforms = WindowUniforms {
                            model_pos: [transform.position[0], transform.position[1]],
                            model_scale: [surface.width as f32, surface.height as f32],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };
                        renderer.update_window_uniforms(uniforms);
                    }''',
    '''                    if let Ok((transform, surface, border, glow)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect)>(entity) {
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        let projection = self.player.projection_matrix(aspect);
                        
                        let uniforms = WindowUniforms {
                            model_pos: [transform.position[0], transform.position[1]],
                            model_scale: [surface.width as f32, surface.height as f32],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                        };
                        renderer.update_window_uniforms(uniforms);
                        
                        // 🆕 Обновляем chrome uniforms
                        border.update(delta_time);
                        
                        let chrome_uniforms = ChromeUniforms {
                            window_pos: [transform.position[0], transform.position[1]],
                            window_size: [surface.width as f32, surface.height as f32],
                            border_thickness: border.config.thickness,
                            border_color: border.config.color,
                            corner_radius: border.config.corner_radius,
                            glow_color: glow.config.color,
                            glow_intensity: glow.config.intensity,
                            glow_radius: glow.config.radius,
                            time: border.time,
                        };
                        renderer.update_chrome_uniforms(chrome_uniforms);
                    }'''
)

with open('src/app.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ App обновлён (добавлены chrome компоненты)")

print("\n🎉 Chrome интегрирован в renderer!")
print("🎨 Теперь вокруг окна будет анимированная рамка и glow")
