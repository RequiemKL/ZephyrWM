print("🔧 Меняем путь сокета с /tmp на текущую директорию (./zephyrwm.sock)...\n")

# 1. Обновляем сервер
with open('src/zbridge/server.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'let socket_path = PathBuf::from("/tmp/zephyrwm.sock");',
    'let socket_path = PathBuf::from("./zephyrwm.sock"); // Локальный сокет для избежания проблем с /tmp'
)

with open('src/zbridge/server.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ server.rs обновлен")

# 2. Обновляем клиент
with open('examples/zbridge_test_client.rs', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'UnixStream::connect("/tmp/zephyrwm.sock")',
    'UnixStream::connect("./zephyrwm.sock")'
)

with open('examples/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ zbridge_test_client.rs обновлен")

print("\n🎉 Пути изменены на локальные. Запускаем тест!")
