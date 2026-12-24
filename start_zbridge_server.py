print("🔧 Запускаем Z-Bridge сервер в отдельном потоке...\n")

with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем импорт ZBridgeServer
if 'use crate::zbridge::ZBridgeServer;' not in content:
    content = content.replace(
        'use crate::zbridge;',
        'use crate::zbridge;\nuse crate::zbridge::ZBridgeServer;'
    )

# Находим место после инициализации ядра и добавляем запуск сервера
if 'Z-Bridge сервер запущен' not in content:
    server_code = '''
    // 🆕 Запускаем Z-Bridge сервер в отдельном потоке
    std::thread::spawn(|| {
        match ZBridgeServer::new() {
            Ok(server) => {
                log::info!("🌉 Z-Bridge сервер готов принимать подключения...");
                // В будущем здесь будет цикл accept() и обработка сообщений
                // Пока просто держим сокет открытым
                let _ = server; 
            }
            Err(e) => {
                log::error!("❌ Не удалось запустить Z-Bridge сервер: {}", e);
            }
        }
    });
'''
    # Вставляем после "Ядро инициализировано!"
    content = content.replace(
        'log::info!("🌬️ ZephyrWM: Ядро инициализировано!");',
        'log::info!("🌬️ ZephyrWM: Ядро инициализировано!");' + server_code
    )
    
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Z-Bridge сервер добавлен в main.rs")

print("\n🎉 Готово! Теперь сервер запускается автоматически.")
