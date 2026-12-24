print("🔧 ТЕСТ ПЕРЕДАЧИ DMA-BUF: клиент создает memfd, сервер получает и маппит...\n")

# 1. Обновляем клиент — создаем memfd и отправляем
client_rs_new = '''use std::os::unix::net::UnixStream;
use std::io::Write;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge с DMA-BUF...");
    
    // Подключение к серверу
    let mut stream = None;
    for attempt in 1..=5 {
        match UnixStream::connect("./zephyrwm.sock") {
            Ok(s) => { stream = Some(s); break; }
            Err(e) => {
                eprintln!("⏳ Попытка {}: {}", attempt, e);
                std::thread::sleep(std::time::Duration::from_secs(1));
            }
        }
    }
    
    let stream = match stream {
        Some(s) => s,
        None => { eprintln!("❌ Не удалось подключиться"); return; }
    };
    println!("✅ Подключено к серверу");
    
    // Параметры буфера
    let width = 800u32;
    let height = 600u32;
    let size = (width * height * 4) as usize; // RGBA8
    
    println!("📦 Создаем shared memory (memfd) размером {} байт...", size);
    
    // Создаем memfd (anonymous shared memory)
    let memfd = unsafe {
        libc::memfd_create(b"zephyr-test-buffer\\0".as_ptr() as *const i8, 0)
    };
    
    if memfd < 0 {
        eprintln!("❌ Не удалось создать memfd");
        return;
    }
    println!("✅ memfd создан: fd={}", memfd);
    
    // Устанавливаем размер
    if unsafe { libc::ftruncate(memfd, size as libc::off_t) } < 0 {
        eprintln!("❌ Не удалось установить размер memfd");
        unsafe { libc::close(memfd); }
        return;
    }
    
    // Маппим в память для записи
    let mmap = unsafe {
        libc::mmap(
            std::ptr::null_mut(),
            size,
            libc::PROT_READ | libc::PROT_WRITE,
            libc::MAP_SHARED,
            memfd,
            0,
        )
    };
    
    if mmap == libc::MAP_FAILED {
        eprintln!("❌ Не удалось замапить memfd");
        unsafe { libc::close(memfd); }
        return;
    }
    
    // Заполняем буфер градиентом (RGBA)
    println!("🎨 Заполняем буфер градиентом...");
    let pixels = unsafe { std::slice::from_raw_parts_mut(mmap as *mut u8, size) };
    
    for y in 0..height {
        for x in 0..width {
            let idx = ((y * width + x) * 4) as usize;
            pixels[idx] = (x as f32 / width as f32 * 255.0) as u8;     // R
            pixels[idx + 1] = (y as f32 / height as f32 * 255.0) as u8; // G
            pixels[idx + 2] = 128;                                       // B
            pixels[idx + 3] = 255;                                       // A
        }
    }
    
    // Отправляем сообщение Buffer с fd
    let msg = zephyrwm::zbridge::protocol::ZMessage::new_buffer(
        width as u16,
        height as u16,
        memfd,
    );
    
    println!("📤 Отправляем Buffer сообщение с dma_fd={}...", memfd);
    match zephyrwm::zbridge::protocol::send_message_with_fd(&stream, &msg) {
        Ok(_) => println!("✅ Buffer отправлен"),
        Err(e) => eprintln!("❌ Ошибка отправки: {}", e),
    }
    
    // Ждем подтверждения от сервера (опционально)
    std::thread::sleep(std::time::Duration::from_secs(2));
    
    // Очищаем
    unsafe {
        libc::munmap(mmap, size);
        libc::close(memfd);
    }
    
    println!("🎉 Тест DMA-BUF завершен");
}
'''

with open('examples/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
    f.write(client_rs_new)
print("✅ Клиент обновлен: создает memfd, заполняет градиентом, отправляет fd")

# 2. Обновляем сервер — получает fd, маппит, читает данные
main_rs_new = '''//! # ZephyrWM
//! 
//! Next-generation, spatial 3D window manager and compositor.

mod app;
mod components;
mod renderer;
mod math;
mod player;
mod chrome;
mod toolbar;
mod zbridge;
mod config;

use app::App;
use log::info;
use winit::event_loop::EventLoop;

fn main() {
    env_logger::builder()
        .filter_level(log::LevelFilter::Warn)
        .filter_module("zephyrwm", log::LevelFilter::Info)
        .init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");
    info!("🚀 Добро пожаловать в третье измерение (ось Z).");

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
                                        log::error!("❌ Ошибка чтения сообщения: {}", e);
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
'''

with open('src/main.rs', 'w', encoding='utf-8') as f:
    f.write(main_rs_new)
print("✅ Сервер обновлен: получает fd, маппит, читает пиксели, логирует")

print("\n🎉 Код готов к тестированию DMA-BUF передачи!")
