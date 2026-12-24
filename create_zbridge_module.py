import os

print("🔧 Создаем модуль Z-bridge (IPC-сервер для DMA-BUF)...\n")

# Создаем структуру модуля
os.makedirs('src/zbridge', exist_ok=True)

# 1. Основной модуль
with open('src/zbridge/mod.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Z-Bridge Module
//!
//! IPC-сервер для приема приложений через DMA-BUF.
//! Протокол: бинарный, Unix domain sockets.

pub mod server;
pub mod protocol;
pub mod client;

pub use server::ZBridgeServer;
pub use protocol::{ZMessage, ZMessageType};
''')

# 2. Бинарный протокол
with open('src/zbridge/protocol.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Бинарный протокол Z-моста
//!
//! Формат сообщений:
//! - Type (u8): тип сообщения
//! - Length (u32): длина payload
//! - Payload (bytes): данные

use std::os::unix::io::RawFd;

/// Типы сообщений
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ZMessageType {
    /// Клиент хочет подключиться
    Connect = 1,
    /// Клиент отправляет DMA-BUF
    Buffer = 2,
    /// Сервер отправляет событие мыши
    MouseEvent = 3,
    /// Сервер отправляет событие клавиатуры
    KeyEvent = 4,
    /// Клиент закрывается
    Disconnect = 5,
}

/// Заголовок сообщения (9 байт)
#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct ZMessageHeader {
    pub msg_type: u8,
    pub length: u32,
    pub width: u16,
    pub height: u16,
    pub format: u8, // 0 = RGBA8, 1 = BGRA8
}

/// Полное сообщение
#[derive(Debug)]
pub struct ZMessage {
    pub header: ZMessageHeader,
    pub payload: Vec<u8>,
    pub dma_buf_fd: Option<RawFd>,
}

impl ZMessage {
    pub fn new_connect(width: u16, height: u16) -> Self {
        Self {
            header: ZMessageHeader {
                msg_type: ZMessageType::Connect as u8,
                length: 0,
                width,
                height,
                format: 0, // RGBA8
            },
            payload: Vec::new(),
            dma_buf_fd: None,
        }
    }

    pub fn new_buffer(width: u16, height: u16, dma_buf_fd: RawFd) -> Self {
        Self {
            header: ZMessageHeader {
                msg_type: ZMessageType::Buffer as u8,
                length: 0,
                width,
                height,
                format: 0,
            },
            payload: Vec::new(),
            dma_buf_fd: Some(dma_buf_fd),
        }
    }

    pub fn serialize(&self) -> Vec<u8> {
        let mut bytes = Vec::new();
        bytes.push(self.header.msg_type);
        bytes.extend_from_slice(&self.header.length.to_le_bytes());
        bytes.extend_from_slice(&self.header.width.to_le_bytes());
        bytes.extend_from_slice(&self.header.height.to_le_bytes());
        bytes.push(self.header.format);
        bytes.extend_from_slice(&self.payload);
        bytes
    }
}
''')

# 3. IPC-сервер
with open('src/zbridge/server.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Z-Bridge Server
//!
//! Слушает Unix socket и принимает подключения от приложений.

#![allow(dead_code)]

use std::os::unix::net::{UnixListener, UnixStream};
use std::os::unix::io::{AsRawFd, RawFd};
use std::path::PathBuf;
use std::io::{Read, Write};
use log::{info, warn, error};

use super::protocol::{ZMessage, ZMessageHeader, ZMessageType};

/// Z-Bridge сервер
pub struct ZBridgeServer {
    listener: UnixListener,
    socket_path: PathBuf,
}

impl ZBridgeServer {
    /// Создает новый сервер
    pub fn new() -> Result<Self, std::io::Error> {
        let socket_path = PathBuf::from("/tmp/zephyrwm.sock");
        
        // Удаляем старый сокет, если есть
        if socket_path.exists() {
            std::fs::remove_file(&socket_path)?;
        }
        
        let listener = UnixListener::bind(&socket_path)?;
        info!("🌉 Z-Bridge сервер запущен на {:?}", socket_path);
        
        Ok(Self {
            listener,
            socket_path,
        })
    }

    /// Принимает подключение
    pub fn accept(&self) -> Result<UnixStream, std::io::Error> {
        let (stream, addr) = self.listener.accept()?;
        info!("🔌 Новое подключение от {:?}", addr);
        Ok(stream)
    }

    /// Читает сообщение из потока
    pub fn read_message(stream: &mut UnixStream) -> Result<ZMessage, std::io::Error> {
        let mut header_bytes = [0u8; 9];
        stream.read_exact(&mut header_bytes)?;
        
        let header = ZMessageHeader {
            msg_type: header_bytes[0],
            length: u32::from_le_bytes([header_bytes[1], header_bytes[2], header_bytes[3], header_bytes[4]]),
            width: u16::from_le_bytes([header_bytes[5], header_bytes[6]]),
            height: u16::from_le_bytes([header_bytes[7], header_bytes[8]]),
            format: 0, // TODO: прочитать из header_bytes[9]
        };
        
        let mut payload = vec![0u8; header.length as usize];
        if header.length > 0 {
            stream.read_exact(&mut payload)?;
        }
        
        // TODO: Получить DMA-BUF fd через recvmsg
        
        Ok(ZMessage {
            header,
            payload,
            dma_buf_fd: None,
        })
    }
}

impl Drop for ZBridgeServer {
    fn drop(&mut self) {
        if self.socket_path.exists() {
            let _ = std::fs::remove_file(&self.socket_path);
        }
    }
}
''')

# 4. Тестовый клиент
with open('src/zbridge/client.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Тестовый Z-Bridge клиент
//!
//! Простой клиент для тестирования протокола.

#![allow(dead_code)]

use std::os::unix::net::UnixStream;
use std::io::Write;
use log::info;

use super::protocol::ZMessage;

/// Тестовый клиент
pub struct ZBridgeClient {
    stream: UnixStream,
}

impl ZBridgeClient {
    /// Подключается к серверу
    pub fn connect() -> Result<Self, std::io::Error> {
        let stream = UnixStream::connect("/tmp/zephyrwm.sock")?;
        info!("🔌 Подключено к Z-Bridge серверу");
        Ok(Self { stream })
    }

    /// Отправляет сообщение
    pub fn send_message(&mut self, msg: &ZMessage) -> Result<(), std::io::Error> {
        let bytes = msg.serialize();
        self.stream.write_all(&bytes)?;
        Ok(())
    }
}
''')

print("✅ Модуль zbridge создан (server.rs, protocol.rs, client.rs)")

# 5. Добавляем модуль в main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'mod zbridge;' not in content:
    content = content.replace(
        'mod toolbar;',
        'mod toolbar;\nmod zbridge;  // 🆕 IPC-сервер для приема приложений через DMA-BUF'
    )
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен mod zbridge в main.rs")

print("\n🎉 Z-Bridge модуль создан!")
print("📦 Следующий шаг: интегрировать DMA-BUF в wgpu")
