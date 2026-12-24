//! # ZephyrWM
//! 
//! Next-generation, spatial 3D window manager and compositor.

mod app;
mod components;
mod renderer;  // 🆕 Чистый Vulkan рендерер на ash
mod math;
mod player;
mod chrome;
mod toolbar;
mod zbridge;
mod config;

use app::App;
use log::{info, warn};
use winit::event_loop::EventLoop;

fn main() {
    env_logger::builder()
        .filter_level(log::LevelFilter::Warn)
        .filter_module("zephyrwm", log::LevelFilter::Info)
        .init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");
    info!("🚀 Добро пожаловать в третье измерение (ось Z).");
    // 🆕 Инициализируем Vulkan импортер DMA-BUF
    if crate::zbridge::dmabuf_import::check_dmabuf_support() {
        if crate::zbridge::dmabuf_import::init_importer() {
            info!("🚀 Vulkan импортер DMA-BUF готов к работе (нулевое копирование)");
        } else {
            warn!("⚠️ Не удалось инициализировать импортер");
        }
    } else {
        warn!("⚠️ Прямой импорт DMA-BUF не поддерживается");
    }


    // 🆕 Запускаем Z-Bridge сервер в отдельном потоке
    std::thread::spawn(|| {
        match crate::zbridge::ZBridgeServer::new() {
            Ok(server) => {
                log::info!("🌉 Z-Bridge сервер запущен и готов принимать подключения на ./zephyrwm.sock");
                
                loop {
                    match server.accept() {
                        Ok(mut stream) => {
                            log::info!("🔌 Новое подключение принято, читаем сообщения...");
                            
                            loop {
                                match crate::zbridge::protocol::recv_message_with_fd(&mut stream) {
                                    Ok(msg) => {
                                        let msg_type = match msg.header.msg_type {
                                            1 => "Connect",
                                            2 => "Buffer",
                                            3 => "MouseEvent",
                                            4 => "KeyEvent",
                                            5 => "Disconnect",
                                            _ => "Unknown",
                                        };
                                        
                                        log::info!(
                                            "📨 Получено сообщение: type={}, size={}x{}, format={}, dma_fd={:?}",
                                            msg_type,
                                            msg.header.width,
                                            msg.header.height,
                                            msg.header.format,
                                            msg.dma_buf_fd
                                        );
                                        
                                        // Если это Buffer с dma_fd — маппим и читаем
                                        if msg.header.msg_type == 2 {
                                            if let Some(fd) = msg.dma_buf_fd {
                                                let width = msg.header.width as u32;
                                                let height = msg.header.height as u32;
                                                let size = (width * height * 4) as usize;
                                                
                                                log::info!("🗺️ Маппим DMA-BUF fd={} в память ({} байт)...", fd, size);
                                                
                                                // Маппим fd в память
                                                let mmap = unsafe {
                                                    libc::mmap(
                                                        std::ptr::null_mut(),
                                                        size,
                                                        libc::PROT_READ,
                                                        libc::MAP_SHARED,
                                                        fd,
                                                        0,
                                                    )
                                                };
                                                
                                                if mmap == libc::MAP_FAILED {
                                                    log::error!("❌ Не удалось замапить DMA-BUF");
                                                } else {
                                                    log::info!("✅ DMA-BUF замаплен успешно");
                                                    
                                                    // Читаем первые несколько пикселей для проверки
                                                    let pixels = unsafe {
                                                        std::slice::from_raw_parts(mmap as *const u8, size.min(16))
                                                    };
                                                    
                                                    log::info!("🔍 Первые 4 пикселя (RGBA):");
                                                    for i in 0..4 {
                                                        let idx = i * 4;
                                                        log::info!(
                                                            "  Пиксель {}: R={}, G={}, B={}, A={}",
                                                            i,
                                                            pixels[idx],
                                                            pixels[idx + 1],
                                                            pixels[idx + 2],
                                                            pixels[idx + 3]
                                                        );
                                                    }
                                                    
                                                    // Проверяем последний пиксель
                                                    if size >= 4 {
                                                        let last_idx = size - 4;
                                                        let last_pixels = unsafe {
                                                            std::slice::from_raw_parts(
                                                                (mmap as *const u8).add(last_idx),
                                                                4
                                                            )
                                                        };
                                                        log::info!(
                                                            "🔍 Последний пиксель: R={}, G={}, B={}, A={}",
                                                            last_pixels[0],
                                                            last_pixels[1],
                                                            last_pixels[2],
                                                            last_pixels[3]
                                                        );
                                                    }
                                                    
                                                    // Размаппиваем
                                                    unsafe {
                                                        libc::munmap(mmap, size);
                                                    }
                                                    log::info!("✅ DMA-BUF размаплен");
                                                }
                                                
                                                // Закрываем fd
                                                unsafe {
                                                    libc::close(fd);
                                                }
                                            }
                                        }
                                        
                                        if msg.header.msg_type == 5 {
                                            log::info!("👋 Клиент отключился");
                                            break;
                                        }
                                    }
                                    Err(e) => {
                                        if e.kind() == std::io::ErrorKind::UnexpectedEof {
                                            log::info!("👋 Клиент закрыл соединение");
                                        } else {
                                            log::error!("❌ Ошибка чтения сообщения: {}", e);
                                        }
                                        break;
                                    }
                                }
                            }
                        }
                        Err(e) => {
                            log::error!("❌ Ошибка accept: {}", e);
                            break;
                        }
                    }
                }
            }
            Err(e) => {
                log::error!("❌ Не удалось запустить Z-Bridge сервер: {}", e);
            }
        }
    });

    let event_loop = EventLoop::new().unwrap();
    let mut app = App::new();
    
    event_loop.run_app(&mut app).unwrap();
}
