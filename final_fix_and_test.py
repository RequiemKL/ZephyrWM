import os

print("🔧 ФИНАЛЬНОЕ ИСПРАВЛЕНИЕ И ТЕСТ...\n")

# 1. Чистим Cargo.toml от дублирующегося [[bin]]
with open('Cargo.toml', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
skip_bin = False
for line in lines:
    if line.strip() == '[[bin]]':
        skip_bin = True
        continue
    if skip_bin:
        if line.strip().startswith('name =') or line.strip().startswith('path ='):
            continue
        else:
            skip_bin = False
            new_lines.append(line)
    else:
        new_lines.append(line)

with open('Cargo.toml', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)
print("✅ Cargo.toml очищен от дублирующегося [[bin]]")

# 2. Убедимся, что пример лежит в examples/
os.makedirs('examples', exist_ok=True)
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

print("\n🎉 Файлы исправлены. Теперь запускаем тест!")
