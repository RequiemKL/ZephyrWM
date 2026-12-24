with open('src/zbridge/server.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Заменяем весь файл на версию с отладкой
new_content = '''use std::os::unix::net::UnixListener;
use std::path::PathBuf;
use log::{info, error};

pub struct ZBridgeServer {
    listener: UnixListener,
    socket_path: PathBuf,
}

impl ZBridgeServer {
    pub fn new() -> Result<Self, std::io::Error> {
        let socket_path = PathBuf::from("./zephyrwm.sock");
        
        // Удаляем старый сокет, если есть
        if socket_path.exists() {
            info!("🗑️ Удаляем старый сокет: {:?}", socket_path);
            std::fs::remove_file(&socket_path)?;
        }
        
        info!("🔗 Создаем сокет: {:?}", socket_path);
        let listener = UnixListener::bind(&socket_path)?;
        
        // Проверяем, что сокет действительно создан
        if socket_path.exists() {
            info!("✅ Сокет успешно создан: {:?}", socket_path);
        } else {
            error!("❌ Сокет НЕ создан после bind()!");
        }
        
        Ok(Self { listener, socket_path })
    }

    pub fn accept(&self) -> Result<std::os::unix::net::UnixStream, std::io::Error> {
        let (stream, addr) = self.listener.accept()?;
        info!("🔌 Новое подключение от {:?}", addr);
        Ok(stream)
    }
}

impl Drop for ZBridgeServer {
    fn drop(&mut self) {
        info!("🛑 Drop ZBridgeServer - удаляем сокет: {:?}", self.socket_path);
        if self.socket_path.exists() {
            let _ = std::fs::remove_file(&self.socket_path);
        }
    }
}
'''

with open('src/zbridge/server.rs', 'w', encoding='utf-8') as f:
    f.write(new_content)
print("✅ server.rs обновлен с отладкой")
