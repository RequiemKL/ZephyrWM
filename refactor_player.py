import os

def write_file(filepath, content):
    """Полная перезапись файла (используем только для новых файлов)"""
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Создан файл: {filepath}")

def replace_in_file(filepath, old_str, new_str):
    """Точечная замена строки в существующем файле"""
    try:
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
    except Exception as e:
        print(f"❌ Ошибка: {filepath}: {e}")
        return False

print("🔧 Применяем архитектурный рефакторинг...\n")

# ============================================
# 1. Создаём новый модуль player.rs
# ============================================
write_file('src/player.rs', '''//! # Player Module
//!
//! Игрок (пользователь) в 3D-пространстве ZephyrWM.
//! Включает камеру, настройки и (в будущем) модельку, инвентарь и состояние.

use crate::math::{Mat4, Vec3};

/// Настройки игрока (кастомизируемые пользователем).
#[derive(Clone, Debug)]
pub struct PlayerSettings {
    /// Чувствительность мыши (по умолчанию 0.002)
    pub mouse_sensitivity: f32,
    /// Угол обзора камеры в градусах (Field of View)
    pub fov_degrees: f32,
    /// Ближняя плоскость отсечения
    pub near_plane: f32,
    /// Дальняя плоскость отсечения
    pub far_plane: f32,
    /// Скорость перемещения (для будущего WASD)
    pub move_speed: f32,
}

impl Default for PlayerSettings {
    fn default() -> Self {
        Self {
            mouse_sensitivity: 0.002,
            fov_degrees: 75.0,
            near_plane: 0.1,
            far_plane: 100.0,
            move_speed: 5.0,
        }
    }
}

/// Камера игрока.
#[derive(Clone, Debug)]
pub struct Camera {
    pub position: Vec3,
    pub yaw: f32,
    pub pitch: f32,
    pub is_cursor_locked: bool,
}

impl Camera {
    pub fn new() -> Self {
        Self {
            // Камера в -Z, смотрит на объект в (0,0,0) — это FPS-вид от первого лица
            position: Vec3::new(0.0, 0.0, -2.0),
            yaw: 0.0,
            pitch: 0.0,
            is_cursor_locked: false,
        }
    }

    pub fn apply_mouse_delta(&mut self, delta_x: f32, delta_y: f32, sensitivity: f32) {
        self.yaw -= delta_x * sensitivity;
        self.pitch -= delta_y * sensitivity;
        
        const PITCH_LIMIT: f32 = std::f32::consts::FRAC_PI_2 - 0.01;
        self.pitch = self.pitch.clamp(-PITCH_LIMIT, PITCH_LIMIT);
    }

    /// Вектор направления взгляда (forward). В LH системе камера смотрит в +Z.
    pub fn forward(&self) -> Vec3 {
        Vec3::new(
            self.yaw.sin() * self.pitch.cos(),
            self.pitch.sin(),
            self.yaw.cos() * self.pitch.cos(),
        ).normalize()
    }

    pub fn view_matrix(&self) -> Mat4 {
        let target = self.position + self.forward();
        Mat4::look_at_lh(self.position, target, Vec3::Y)
    }
}

impl Default for Camera {
    fn default() -> Self {
        Self::new()
    }
}

/// Игрок — центральная сущность, управляющая камерой и настройками.
#[derive(Clone, Debug)]
pub struct Player {
    pub camera: Camera,
    pub settings: PlayerSettings,
}

impl Player {
    pub fn new() -> Self {
        Self {
            camera: Camera::new(),
            settings: PlayerSettings::default(),
        }
    }

    /// Вычисляет матрицу проекции на основе настроек FOV и соотношения сторон экрана.
    pub fn projection_matrix(&self, aspect_ratio: f32) -> Mat4 {
        Mat4::perspective_lh(
            self.settings.fov_degrees.to_radians(),
            aspect_ratio,
            self.settings.near_plane,
            self.settings.far_plane,
        )
    }
}

impl Default for Player {
    fn default() -> Self {
        Self::new()
    }
}
''')

# ============================================
# 2. Добавляем perspective_lh в math.rs
# ============================================
replace_in_file('src/math.rs',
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
    }

    /// Создаёт левостороннюю перспективную матрицу проекции (для wgpu/Vulkan).
    /// Z отображается в диапазон [0.0, 1.0] (стандарт Vulkan).
    pub fn perspective_lh(fov_y_radians: f32, aspect_ratio: f32, near: f32, far: f32) -> Self {
        let f = 1.0 / (fov_y_radians / 2.0).tan();
        let range_inv = 1.0 / (far - near);

        Self {
            cols: [
                [f / aspect_ratio, 0.0, 0.0, 0.0],
                [0.0, f, 0.0, 0.0],
                [0.0, 0.0, far * range_inv, 1.0],
                [0.0, 0.0, -near * far * range_inv, 0.0],
            ],
        }
    }
}''')

# ============================================
# 3. Обновляем components/mod.rs — удаляем старую camera
# ============================================
write_file('src/components/mod.rs', '''pub mod transform;
pub mod window_surface;

pub use transform::Transform;
pub use window_surface::WindowSurface;
''')

# Удаляем старый camera.rs (теперь он в player.rs)
if os.path.exists('src/components/camera.rs'):
    os.remove('src/components/camera.rs')
    print("✅ Удалён устаревший src/components/camera.rs")

# ============================================
# 4. Обновляем renderer.rs — добавляем projection в Uniforms
# ============================================
replace_in_file('src/renderer.rs',
    '''pub struct WindowUniforms {
    pub model_pos: [f32; 2],   // X, Y в мировом пространстве
    pub model_scale: [f32; 2], // Ширина, Высота в мировых единицах
    pub view: [[f32; 4]; 4],   // Матрица вида 4x4 из нашей камеры
}''',
    '''pub struct WindowUniforms {
    pub model_pos: [f32; 2],      // X, Y в мировом пространстве
    pub model_scale: [f32; 2],    // Ширина, Высота в мировых единицах
    pub view: [[f32; 4]; 4],      // Матрица вида (camera)
    pub projection: [[f32; 4]; 4], // Матрица проекции (perspective)
}''')

# ============================================
# 5. Обновляем шейдер — умножаем на projection * view
# ============================================
write_file('src/shaders/window.wgsl', '''struct WindowUniforms {
    model_pos: vec2<f32>,
    model_scale: vec2<f32>,
    view: mat4x4<f32>,
    projection: mat4x4<f32>,
}

@group(0) @binding(0)
var<uniform> uniforms: WindowUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) color: vec4<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    var out_pos: vec2<f32>;
    switch (vertex_index) {
        case 0u: { out_pos = vec2<f32>(-1.0, -1.0); }
        case 1u: { out_pos = vec2<f32>( 1.0, -1.0); }
        case 2u: { out_pos = vec2<f32>(-1.0,  1.0); }
        case 3u: { out_pos = vec2<f32>(-1.0,  1.0); }
        case 4u: { out_pos = vec2<f32>( 1.0, -1.0); }
        case 5u: { out_pos = vec2<f32>( 1.0,  1.0); }
        default: { out_pos = vec2<f32>(0.0, 0.0); }
    }

    // 1. Локальные -> Мировые координаты
    let local_pos = vec4<f32>(out_pos.x * uniforms.model_scale.x, out_pos.y * uniforms.model_scale.y, 0.0, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    
    // 2. Мировые -> Координаты камеры (View)
    let view_pos = uniforms.view * world_pos;
    
    // 3. Координаты камеры -> Clip Space (Projection)
    let clip_pos = uniforms.projection * view_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    out.color = vec4<f32>(0.4, 0.7, 1.0, 0.9); 
    
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    return in.color;
}
''')

# ============================================
# 6. Обновляем app.rs — используем Player вместо Camera
# ============================================
write_file('src/app.rs', '''use crate::components::{Transform, WindowSurface};
use crate::player::Player;
use crate::renderer::{Renderer, WindowUniforms};
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::{DeviceEvent, ElementState, KeyEvent, WindowEvent};
use winit::event_loop::ActiveEventLoop;
use winit::keyboard::KeyCode;
use winit::window::{CursorGrabMode, Window, WindowId};

pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player, // 🆕 Игрок заменяет Camera
    test_window_entity: Option<hecs::Entity>,
}

impl App {
    pub fn new() -> Self {
        Self {
            window: None,
            world: World::new(),
            renderer: None,
            player: Player::new(),
            test_window_entity: None,
        }
    }
}

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = Arc::new(
                event_loop
                    .create_window(
                        winit::window::Window::default_attributes()
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: Player & Projection]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            // Окно в мировых координатах (0, 0, 0), размером 1x1 единица
            let transform = Transform::new(0.0, 0.0, 0.0);
            let surface = WindowSurface::new(1, 1, "Тестовое 3D окно");
            
            let entity = self.world.spawn((transform.clone(), surface.clone()));
            self.test_window_entity = Some(entity);
            
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);

            let window_clone = window.clone();
            let renderer = pollster::block_on(Renderer::new(window_clone));
            self.renderer = Some(renderer);
            self.window = Some(window);
            
            if let Some(win) = &self.window {
                win.request_redraw();
            }
        }
    }

    fn device_event(&mut self, _event_loop: &ActiveEventLoop, _device_id: winit::event::DeviceId, event: DeviceEvent) {
        if let DeviceEvent::MouseMotion { delta: (delta_x, delta_y) } = event {
            if self.player.camera.is_cursor_locked {
                // 🆕 Используем чувствительность из PlayerSettings!
                self.player.camera.apply_mouse_delta(
                    delta_x as f32, 
                    delta_y as f32, 
                    self.player.settings.mouse_sensitivity,
                );
                if let Some(win) = &self.window {
                    win.request_redraw();
                }
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _window_id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => {
                info!("👋 Завершение работы ZephyrWM... До встречи в Z-пространстве!");
                self.renderer = None;
                event_loop.exit();
            }
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: winit::keyboard::PhysicalKey::Code(KeyCode::F1), state: ElementState::Pressed, .. }, .. } => {
                if let Some(window) = &self.window {
                    self.player.camera.is_cursor_locked = !self.player.camera.is_cursor_locked;
                    
                    if self.player.camera.is_cursor_locked {
                        let _ = window.set_cursor_grab(CursorGrabMode::Locked);
                        window.set_cursor_visible(false);
                        info!("🔒 Курсор захвачен. F1/Escape — выход.");
                    } else {
                        let _ = window.set_cursor_grab(CursorGrabMode::None);
                        window.set_cursor_visible(true);
                        info!("🔓 Курсор освобожден.");
                    }
                }
            }
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: winit::keyboard::PhysicalKey::Code(KeyCode::Escape), state: ElementState::Pressed, .. }, .. } => {
                if self.player.camera.is_cursor_locked {
                    if let Some(window) = &self.window {
                        self.player.camera.is_cursor_locked = false;
                        let _ = window.set_cursor_grab(CursorGrabMode::None);
                        window.set_cursor_visible(true);
                    }
                } else {
                    event_loop.exit();
                }
            }
            WindowEvent::Resized(new_size) => {
                if let Some(renderer) = &mut self.renderer {
                    renderer.resize(new_size);
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            WindowEvent::RedrawRequested => {
                if let (Some(renderer), Some(entity), Some(window)) = (&mut self.renderer, self.test_window_entity, &self.window) {
                    if let Ok((transform, surface)) = self.world.query_one_mut::<(&Transform, &WindowSurface)>(entity) {
                        // 🆕 Вычисляем projection с учётом реального aspect ratio окна
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        let projection = self.player.projection_matrix(aspect);
                        
                        let uniforms = WindowUniforms {
                            model_pos: [transform.position[0], transform.position[1]],
                            model_scale: [surface.width as f32, surface.height as f32],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols, // 🆕 Передаём матрицу проекции!
                        };
                        renderer.update_window_uniforms(uniforms);
                    }
                    renderer.render();
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            _ => {}
        }
    }
}
''')

# ============================================
# 7. Обновляем main.rs — добавляем модуль player
# ============================================
replace_in_file('src/main.rs',
    '''mod app;
mod components;
mod renderer;
mod math; // 🆕 Наш собственный, оптимизированный math модуль!''',
    '''mod app;
mod components;
mod renderer;
mod math;
mod player; // 🆕 Игрок — камера + настройки + будущая моделька''')

print("\n🎉 Архитектурный рефакторинг завершён!")
print("📦 Создан модуль Player (камера + настройки)")
print("📐 Добавлена перспективная проекция")
print("🎥 Камера теперь от первого лица (FPS-вид)")
