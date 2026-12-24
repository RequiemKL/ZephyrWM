import os
import shutil

print("🔧 ИСПРАВЛЯЕМ ВСЁ НА ОСНОВЕ РЕАЛЬНЫХ ФАЙЛОВ...\n")

# 1. Исправляем Cargo.toml (меняем tests на examples)
with open('Cargo.toml', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'path = "tests/zbridge_test_client.rs"',
    'path = "examples/zbridge_test_client.rs"'
)

with open('Cargo.toml', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ Cargo.toml исправлен (путь изменен на examples/)")

# 2. Создаем директорию examples и перемещаем туда клиент (если он еще в tests)
os.makedirs('examples', exist_ok=True)
if os.path.exists('tests/zbridge_test_client.rs'):
    shutil.move('tests/zbridge_test_client.rs', 'examples/zbridge_test_client.rs')
    print("✅ Клиент перемещен в examples/")

# Если файла нигде нет, создаем его заново
if not os.path.exists('examples/zbridge_test_client.rs'):
    with open('examples/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
        f.write('''use std::os::unix::net::UnixStream;
use std::io::Write;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge...");
    let mut stream = None;
    for attempt in 1..=5 {
        match UnixStream::connect("/tmp/zephyrwm.sock") {
            Ok(s) => { stream = Some(s); break; }
            Err(e) => {
                eprintln!("⏳ Попытка {}: {}", attempt, e);
                std::thread::sleep(std::time::Duration::from_secs(1));
            }
        }
    }
    let mut stream = match stream {
        Some(s) => s,
        None => { eprintln!("❌ Не удалось подключиться"); return; }
    };
    println!("✅ Подключено к серверу");
    
    let width = 800u16;
    let height = 600u16;
    let header = [
        1u8, 0, 0, 0, 0,
        (width & 0xFF) as u8, ((width >> 8) & 0xFF) as u8,
        (height & 0xFF) as u8, ((height >> 8) & 0xFF) as u8, 0,
    ];
    stream.write_all(&header).unwrap();
    println!("✅ Отправлено сообщение Connect");
}
''')
    print("✅ Создан examples/zbridge_test_client.rs")

# 3. Исправляем main.rs (вставляем сервер ПОСЛЕ .init();)
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Ищем ТОЧНУЮ строку из твоего вывода
old_text = """.init();

    info!("🌬️ ZephyrWM: Ядро инициализировано!");"""

new_text = """.init();

    // 🆕 Запускаем Z-Bridge сервер в отдельном потоке
    std::thread::spawn(|| {
        match crate::zbridge::ZBridgeServer::new() {
            Ok(_server) => {
                log::info!("🌉 Z-Bridge сервер запущен и готов принимать подключения на /tmp/zephyrwm.sock");
            }
            Err(e) => {
                log::error!("❌ Не удалось запустить Z-Bridge сервер: {}", e);
            }
        }
    });

    info!("🌬️ ZephyrWM: Ядро инициализировано!");"""

if old_text in content:
    content = content.replace(old_text, new_text)
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ main.rs исправлен: сервер запускается после инициализации логгера")
else:
    print("⚠️ Не нашел точное совпадение в main.rs, проверь вручную")

print("\n🎉 ВСЁ ИСПРАВЛЕНО. МОЖНО СОБИРАТЬ.")
