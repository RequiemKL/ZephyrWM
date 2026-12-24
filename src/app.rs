use crate::chrome::{BorderConfig, GlowConfig, WindowBorder, GlowEffect};
#[allow(unused_imports)]
use crate::toolbar::Toolbar;
use crate::components::{Transform, WindowSurface};
use crate::config::{parse_keycode, Config};
use crate::player::{InteractionMode, MovementMode, Player};
use crate::renderer::{ChromeUniforms, Renderer, ToolbarItemUniform, ToolbarUniform, WindowUniforms};
use crate::zbridge::dmabuf_import::DmaBufImporter;
use std::sync::mpsc;
use std::os::unix::io::RawFd;
use hecs::World;
use log::info;
use std::sync::Arc;
use winit::application::ApplicationHandler;
use winit::event::{DeviceEvent, ElementState, KeyEvent, WindowEvent};
use winit::event_loop::ActiveEventLoop;
use winit::keyboard::{KeyCode, PhysicalKey};
use winit::window::{CursorGrabMode, Window, WindowId};

pub struct App {
    window: Option<Arc<Window>>,
    world: World,
    renderer: Option<Renderer>,
    player: Player,
    config: Config,
    test_window_entity: Option<hecs::Entity>,
    pub dmabuf_importer: Option<DmaBufImporter>,
    pub rx: mpsc::Receiver<(RawFd, u32, u32)>,

}

impl App {
    pub fn new(rx: mpsc::Receiver<(RawFd, u32, u32)>) -> Self {
        let config = Config::load();
        let mut player = Player::new();
        
        // Применяем настройки из конфига
        player.settings.mouse_sensitivity = config.player.mouse_sensitivity;
        player.settings.fov_degrees = config.player.fov;
        player.settings.move_speed = config.player.move_speed;
        player.settings.jump_force = config.player.jump_force;
        player.settings.gravity = config.player.gravity;
        
        log::info!("🚶 Стартовый режим: Walking (строгая ходьба по полу, Space для прыжка)");
        log::info!("🎮 Нажми 'V' для полёта, 'Tab' для обычного курсора");
        
        Self {
            window: None,
            world: World::new(),
            renderer: None,
            player,
            config,
            rx,
            test_window_entity: None,
            dmabuf_importer: None,
        }
    }
}


/// Вычисляет layout toolbar для рендеринга

/// Вычисляет layout toolbar для рендеринга (ВСЕ массивы строго [f32; 4] для 16-байтного выравнивания)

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
                    size: [button_size * aspect * 0.8, button_size * 0.8, 0.0, 0.0],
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

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_none() {
            let window = Arc::new(
                event_loop
                    .create_window(
                        winit::window::Window::default_attributes()
                            .with_title("ZephyrWM 🌬️ [Pre-Alpha: Config Driven]")
                            .with_inner_size(winit::dpi::LogicalSize::new(1280, 720)),
                    )
                    .unwrap(),
            );
            info!("🪟 Окно ZephyrWM создано!");
            
            let transform = Transform::new(0.0, 0.0, 0.0);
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
            
            // 🆕 Создаём toolbars из конфига
            let toolbars: Vec<Toolbar> = self.config.window.chrome.toolbars
                .clone()
                .into_iter()
                .map(Toolbar::from)
                .collect();
            
            log::info!("🎛️ Создано {} toolbar(s) для окна", toolbars.len());
            
            let entity = self.world.spawn((transform.clone(), surface.clone(), border, glow, toolbars));
            self.test_window_entity = Some(entity);
            
            info!("📦 Создано первое 3D-окно в ECS: {:?}", entity);

            let window_clone = window.clone();
            let mut renderer = Renderer::new(&window_clone).expect("Не удалось инициализировать Vulkan рендерер");
                    
                    // 🆕 Создаем DmaBufImporter, используя device из Renderer
                    let dmabuf_importer = DmaBufImporter::new_with_device(
                        &renderer.instance,
                        renderer.physical_device,
                        &renderer.device,
                    );
                    log::info!("🚀 DmaBufImporter создан на device Renderer — готов к нулевому копированию!");
                    
                    // Сохраняем импортер в App
                    self.dmabuf_importer = Some(dmabuf_importer);
                    
                    // 🆕 Настраиваем Graphics Pipeline для текстур
                    renderer.setup_texture_pipeline().expect("Не удалось настроить texture pipeline");
                    renderer.create_test_texture(800, 600).expect("Не удалось создать тестовую текстуру");
                    self.renderer = Some(renderer);
            self.window = Some(window);
            
            if let Some(win) = &self.window {
                win.request_redraw();
            }
        }
    }

    fn device_event(&mut self, _event_loop: &ActiveEventLoop, _device_id: winit::event::DeviceId, event: DeviceEvent) {
        if let DeviceEvent::MouseMotion { delta: (delta_x, delta_y) } = event {
            if self.player.interaction_mode == InteractionMode::Immersive {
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
            WindowEvent::KeyboardInput { event: KeyEvent { physical_key: PhysicalKey::Code(key), state, .. }, .. } => {
                let pressed = state == ElementState::Pressed;
                let kb = &self.config.keybinds;

                // 🎮 Обработка переключения режимов (только при нажатии)
                if pressed {
                    if parse_keycode(&kb.toggle_pointer) == Some(key) {
                        self.player.interaction_mode = match self.player.interaction_mode {
                            InteractionMode::Immersive => {
                                if let Some(window) = &self.window {
                                    let _ = window.set_cursor_grab(CursorGrabMode::None);
                                    window.set_cursor_visible(true);
                                }
                                info!("🖱️ Режим: Pointer (обычный курсор)");
                                InteractionMode::Pointer
                            }
                            InteractionMode::Pointer => {
                                if let Some(window) = &self.window {
                                    let _ = window.set_cursor_grab(CursorGrabMode::Locked);
                                    window.set_cursor_visible(false);
                                }
                                info!("🎯 Режим: Immersive (кроссхейр)");
                                InteractionMode::Immersive
                            }
                        };
                    }

                    if parse_keycode(&kb.toggle_flying) == Some(key) {
                        self.player.movement_mode = match self.player.movement_mode {
                            MovementMode::Walking => {
                                info!("🕊️ Режим: Flying (полёт)");
                                MovementMode::Flying
                            }
                            MovementMode::Flying => {
                                info!("🚶 Режим: Walking (ходьба с гравитацией)");
                                MovementMode::Walking
                            }
                        };
                    }
                }

                // 🕹️ Обработка движения (зависит от настройки allow_movement_in_pointer)
                let can_move = self.player.interaction_mode == InteractionMode::Immersive 
                            || self.config.player.allow_movement_in_pointer;

                if can_move {
                    if parse_keycode(&kb.forward) == Some(key) { self.player.movement.forward = pressed; }
                    if parse_keycode(&kb.backward) == Some(key) { self.player.movement.backward = pressed; }
                    if parse_keycode(&kb.left) == Some(key) { self.player.movement.left = pressed; }
                    if parse_keycode(&kb.right) == Some(key) { self.player.movement.right = pressed; }
                    
                    // Разделяем управление для Walking и Flying
                    if self.player.movement_mode == MovementMode::Flying {
                        if parse_keycode(&kb.fly_up) == Some(key) { self.player.movement.fly_up = pressed; }
                        if parse_keycode(&kb.fly_down) == Some(key) { self.player.movement.fly_down = pressed; }
                    } else {
                        if parse_keycode(&kb.jump) == Some(key) { self.player.movement.jump = pressed; }
                        if parse_keycode(&kb.crouch) == Some(key) { self.player.movement.crouch = pressed; }
                    }
                }
                
                // Escape для выхода, если не в иммерсивном режиме (или если это забинжено)
                if pressed && key == KeyCode::Escape && self.player.interaction_mode == InteractionMode::Pointer {
                    event_loop.exit();
                }
            }
            WindowEvent::Resized(new_size) => {
                if let Some(renderer) = &mut self.renderer {
                    renderer.resize(new_size.width, new_size.height);
                }
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            WindowEvent::RedrawRequested => {
                if let (Some(renderer), Some(entity), Some(window)) = (&mut self.renderer, self.test_window_entity, &self.window) {
                    // ⚙️ Обновляем физику и перемещение каждый кадр
                    let delta_time = self.player.update_delta_time();
                    self.player.update_physics(delta_time);

                    if let Ok((transform, surface, border, _glow, toolbars)) = self.world.query_one_mut::<(&Transform, &WindowSurface, &mut WindowBorder, &GlowEffect, &Vec<crate::toolbar::Toolbar>)>(entity) {
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        let projection = self.player.projection_matrix(aspect);
                        
                        let uniforms = WindowUniforms {
                            model_pos: [transform.position[0], transform.position[1], 0.0, 0.0],
                            model_scale: [surface.width as f32, surface.height as f32, 0.0, 0.0],
                            view: self.player.camera.view_matrix().cols,
                            projection: projection.cols,
                            color: [1.0, 1.0, 1.0, 1.0],
                        };
                        renderer.update_window_uniforms(uniforms);
                        
                        // 🆕 Обновляем chrome uniforms
                        border.update(delta_time);
                        
                        let size = window.inner_size();
                        let aspect = size.width as f32 / size.height as f32;
                        
                        // 🆕 Вычисляем toolbar layout из ECS
                                                let (toolbar_uniform, toolbar_items, toolbar_items_count) = if !toolbars.is_empty() {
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
                        };
                        renderer.update_chrome_uniforms(chrome_uniforms);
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

    fn about_to_wait(&mut self, _event_loop: &ActiveEventLoop) {
        // 🆕 Проверяем канал на наличие новых DMA-BUF от клиента (каждый кадр)
        while let Ok((fd, w, h)) = self.rx.try_recv() {
            log::info!("📥 Получен DMA-BUF fd={} ({}x{}) из канала", fd, w, h);
            if let Some(ref importer) = self.dmabuf_importer {
                unsafe {
                    match importer.import(fd, w, h) {
                        Ok(dmabuf) => {
                            log::info!("✅ DMA-BUF импортирован (image={:?}), создаём texture view...", dmabuf.image);
                            if let Some(ref mut renderer) = self.renderer {
                                match renderer.create_texture_view(dmabuf) {
                                    Ok(texture) => {
                                        renderer.current_texture = Some(texture);
                                        log::info!("🎨 Текстура создана, запрашиваем перерисовку");
                                    }
                                    Err(e) => log::error!("❌ Ошибка создания texture view: {}", e),
                                }
                            }
                        }
                        Err(e) => log::error!("❌ Ошибка импорта DMA-BUF: {}", e),
                    }
                }
            }
        }
        
        // Непрерывный рендеринг
        if let Some(window) = &self.window {
            window.request_redraw();
        }
    }
}
