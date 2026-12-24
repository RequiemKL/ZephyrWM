print("🔧 Исправляем время жизни сервера — он должен жить вечно в потоке...\n")

# 1. Обновляем main.rs — сервер теперь в бесконечном цикле
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим старый блок запуска сервера и заменяем на правильный
import re

# Паттерн для поиска старого блока
old_pattern = r'std::thread::spawn\(\|\| \{[\s\S]*?match crate::zbridge::ZBridgeServer::new\(\)[\s\S]*?\}\s*\}\);\s*'

new_server_code = '''    // 🆕 Запускаем Z-Bridge сервер в отдельном потоке (живет вечно)
    std::thread::spawn(|| {
        match crate::zbridge::ZBridgeServer::new() {
            Ok(server) => {
                log::info!("🌉 Z-Bridge сервер запущен и готов принимать подключения на ./zephyrwm.sock");
                // ВАЖНО: сервер живет в этом цикле, пока поток не завершится
                loop {
                    match server.accept() {
                        Ok(mut stream) => {
                            log::info!("🔌 Новое подключение принято!");
                            // В будущем: читать сообщения, обрабатывать DMA-BUF
                            // Пока просто держим соединение открытым
                            std::thread::sleep(std::time::Duration::from_secs(3600));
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
'''

if re.search(old_pattern, content):
    content = re.sub(old_pattern, new_server_code, content)
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ main.rs: сервер теперь живет в бесконечном цикле accept()")
else:
    print("⚠️ Не нашел старый блок через regex, пробуем точную замену...")
    # Альтернатива: ищем по маркеру
    if 'std::thread::spawn(|| {' in content and 'ZBridgeServer::new()' in content:
        # Находим начало и конец блока
        start = content.find('    // 🆕 Запускаем Z-Bridge сервер')
        if start == -1:
            start = content.find('    std::thread::spawn(|| {')
        
        if start != -1:
            # Находим закрывающую });
            end = content.find('    });', start)
            if end != -1:
                end += len('    });')
                content = content[:start] + new_server_code + content[end:]
                with open('src/main.rs', 'w', encoding='utf-8') as f:
                    f.write(content)
                print("✅ main.rs обновлен (альтернативный метод)")
            else:
                print("❌ Не найден конец блока")
        else:
            print("❌ Не найден start блока")
    else:
        print("❌ Код запуска сервера не найден в main.rs")

print("\n🎉 Сервер теперь будет жить вечно внутри потока!")
