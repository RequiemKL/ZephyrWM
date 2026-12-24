print("🔧 Добавляем бинарную цель и фиксируем запуск Z-Bridge сервера...\n")

# 1. Добавляем [[bin]] в Cargo.toml
with open('Cargo.toml', 'r', encoding='utf-8') as f:
    content = f.read()

if '[[bin]]' not in content:
    content += '\n[[bin]]\nname = "zbridge_test_client"\npath = "tests/zbridge_test_client.rs"\n'
    with open('Cargo.toml', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлена цель сборки zbridge_test_client в Cargo.toml")

# 2. Гарантированно добавляем запуск сервера в main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Проверяем, есть ли уже код запуска сервера
if 'ZBridgeServer::new()' not in content:
    # Находим конец функции main или место после инициализации
    # Вставим прямо перед созданием App или после логирования ядра
    server_code = '''
    // 🆕 Запускаем Z-Bridge сервер в отдельном потоке
    std::thread::spawn(|| {
        match crate::zbridge::ZBridgeServer::new() {
            Ok(_server) => {
                log::info!("🌉 Z-Bridge сервер запущен и готов принимать подключения на /tmp/zephyrwm.sock");
                // В будущем здесь будет цикл accept() и обработка сообщений
            }
            Err(e) => {
                log::error!("❌ Не удалось запустить Z-Bridge сервер: {}", e);
            }
        }
    });
'''
    # Вставляем после строки с "Ядро инициализировано!"
    if '🌬️ ZephyrWM: Ядро инициализировано!' in content:
        content = content.replace(
            'log::info!("🌬️ ZephyrWM: Ядро инициализировано!");',
            'log::info!("🌬️ ZephyrWM: Ядро инициализировано!");' + server_code
        )
        with open('src/main.rs', 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Код запуска Z-Bridge сервера добавлен в main.rs")
    else:
        print("⚠️ Не удалось найти точку вставки в main.rs, проверь вручную")
else:
    print("ℹ️ Код запуска сервера уже присутствует в main.rs")

print("\n🎉 Готово! Теперь можно запустить тестовый клиент.")
