print("🔧 Убираем последние варнинги в zbridge...\n")

with open('src/zbridge/mod.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Заменяем pub use на обычные use с allow, или просто оставляем модули открытыми
content = '''//! # Z-Bridge Module
//!
//! IPC-сервер для приема приложений через DMA-BUF.
//! Протокол: бинарный, Unix domain sockets.

#![allow(dead_code)]
#![allow(unused_imports)]

pub mod server;
pub mod protocol;
pub mod client;
pub mod dmabuf;

// Экспортируем для использования в других модулях
pub use server::ZBridgeServer;
pub use protocol::{ZMessage, ZMessageType, send_message_with_fd, recv_message_with_fd};
pub use dmabuf::import_dmabuf_as_texture;
'''

with open('src/zbridge/mod.rs', 'w', encoding='utf-8') as f:
    f.write(content)
print("✅ zbridge/mod.rs очищен от варнингов")
