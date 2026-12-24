print("🔧 Исправляем запуск сервера и убираем конфликты...\n")

import os

# 1. Удаляем файл из tests/ (он должен быть только в examples/)
if os.path.exists('tests/zbridge_test_client.rs'):
    os.remove('tests/zbridge_test_client.rs')
    print("✅ Удален tests/zbridge_test_client.rs")

# 2. Проверяем main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Ищем код запуска сервера
if 'ZBridgeServer::new()' not in content:
    print("⚠️ Код запуска сервера НЕ найден в main.rs, добавляем...")
    
    # Находим место после инициализации логгера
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
    
    # Вставляем после инициализации логгера
    if 'env_logger::init();' in content:
        content = content.replace(
            'env_logger::init();',
            'env_logger::init();' + server_code
        )
        with open('src/main.rs', 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Код запуска сервера добавлен после env_logger::init()")
    else:
        print("❌ Не найдена точка вставки env_logger::init()")
else:
    print("✅ Код запуска сервера уже есть в main.rs")
    # Проверяем, в правильном ли месте он находится
    if 'fn main()' in content:
        # Находим позицию fn main()
        main_pos = content.find('fn main()')
        server_pos = content.find('ZBridgeServer::new()')
        
        if server_pos < main_pos:
            print("⚠️ Код сервера находится ПЕРЕД fn main(), перемещаем...")
            # Удаляем старый код
            lines = content.split('\n')
            new_lines = []
            skip_until_brace = False
            for i, line in enumerate(lines):
                if 'std::thread::spawn(||' in line and i > 0 and 'ZBridgeServer::new()' in lines[i+1]:
                    skip_until_brace = True
                    continue
                if skip_until_brace:
                    if line.strip() == '});':
                        skip_until_brace = False
                    continue
                new_lines.append(line)
            
            content = '\n'.join(new_lines)
            
            # Добавляем в правильное место
            content = content.replace(
                'env_logger::init();',
                'env_logger::init();' + server_code
            )
            
            with open('src/main.rs', 'w', encoding='utf-8') as f:
                f.write(content)
            print("✅ Код перемещен в правильное место")

print("\n🎉 Готово! Пересобираем...")
