print("🔧 ЗАВЕРШАЕМ ФУНДАМЕНТ ПРОТОКОЛА: чтение сообщений на сервере...\n")

# 1. Обновляем main.rs — сервер теперь читает сообщения в цикле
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
                
                // Бесконечный цикл обработки подключений
                loop {
                    match server.accept() {
                        Ok(mut stream) => {
                            log::info!("🔌 Новое подключение принято, читаем сообщения...");
                            
                            // Читаем сообщения от клиента в цикле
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
                                        
                                        // Если клиент отключился — выходим из цикла чтения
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
print("✅ main.rs: сервер читает сообщения в цикле")

# 2. Обновляем клиент — используем правильный API send_message_with_fd
client_rs_new = '''use std::os::unix::net::UnixStream;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge...");
    
    // Retry-логика подключения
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
    
    // Отправляем сообщение Connect через правильный API
    let width = 800u16;
    let height = 600u16;
    let msg = zephyrwm::zbridge::protocol::ZMessage::new_connect(width, height);
    
    match zephyrwm::zbridge::protocol::send_message_with_fd(&stream, &msg) {
        Ok(_) => println!("✅ Отправлено сообщение Connect ({}x{})", width, height),
        Err(e) => eprintln!("❌ Ошибка отправки: {}", e),
    }
    
    // Отправляем сообщение Disconnect
    let disconnect_msg = zephyrwm::zbridge::protocol::ZMessage {
        header: zephyrwm::zbridge::protocol::ZMessageHeader {
            msg_type: 5, // Disconnect
            length: 0,
            width: 0,
            height: 0,
            format: 0,
        },
        payload: Vec::new(),
        dma_buf_fd: None,
    };
    
    match zephyrwm::zbridge::protocol::send_message_with_fd(&stream, &disconnect_msg) {
        Ok(_) => println!("✅ Отправлено сообщение Disconnect"),
        Err(e) => eprintln!("❌ Ошибка отправки Disconnect: {}", e),
    }
    
    println!("🎉 Тест завершен");
}
'''

with open('examples/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
    f.write(client_rs_new)
print("✅ Клиент использует правильный API send_message_with_fd")

# 3. Делаем модули zbridge публичными, чтобы клиент мог их использовать
with open('src/lib.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # ZephyrWM Library
//! 
//! Публичный API для тестовых клиентов и расширений.

pub mod zbridge;
''')
print("✅ Создан src/lib.rs с публичным модулем zbridge")

print("\n🎉 Фундамент протокола завершен!")
