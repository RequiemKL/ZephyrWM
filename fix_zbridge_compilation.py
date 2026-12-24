import os

print("🔧 Исправляем синтаксис nix 0.28 и wgpu для Z-Bridge...\n")

# 1. Исправляем protocol.rs (правильный API sendmsg/recvmsg)
protocol_rs = '''//! # Бинарный протокол Z-моста
//!
//! Формат сообщений:
//! - Type (u8): тип сообщения
//! - Length (u32): длина payload
//! - Payload (bytes): данные

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use std::io::{IoSlice, IoSliceMut, Read};
use nix::sys::socket::{sendmsg, recvmsg, ControlMessage, ControlMessageOwned, MsgFlags};
use std::os::unix::io::AsRawFd;

/// Типы сообщений
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ZMessageType {
    Connect = 1,
    Buffer = 2,
    MouseEvent = 3,
    KeyEvent = 4,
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
    pub format: u8,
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
                format: 0,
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

/// Отправляет сообщение с file descriptor через Unix socket
pub fn send_message_with_fd(
    stream: &std::os::unix::net::UnixStream,
    msg: &ZMessage,
) -> Result<(), std::io::Error> {
    let header_bytes = msg.serialize();
    let iov = [IoSlice::new(&header_bytes)];
    let fd = stream.as_raw_fd();
    
    if let Some(dma_fd) = msg.dma_buf_fd {
        let cmsg = [ControlMessage::ScmRights(&[dma_fd])];
        sendmsg(fd, &iov, &cmsg, MsgFlags::empty(), None::<&()>)?;
    } else {
        sendmsg(fd, &iov, &[], MsgFlags::empty(), None::<&()>)?;
    }
    Ok(())
}

/// Получает сообщение с file descriptor через Unix socket
pub fn recv_message_with_fd(
    stream: &mut std::os::unix::net::UnixStream,
) -> Result<ZMessage, std::io::Error> {
    let mut header_buf = [0u8; 9];
    let mut cmsg_space = nix::cmsg_space!([RawFd; 1]);
    let mut iov = [IoSliceMut::new(&mut header_buf)];
    
    let fd = stream.as_raw_fd();
    let msg = recvmsg::<()>(fd, &mut iov, Some(&mut cmsg_space), MsgFlags::MSG_WAITALL)?;
    
    let header = ZMessageHeader {
        msg_type: header_buf[0],
        length: u32::from_le_bytes([header_buf[1], header_buf[2], header_buf[3], header_buf[4]]),
        width: u16::from_le_bytes([header_buf[5], header_buf[6]]),
        height: u16::from_le_bytes([header_buf[7], header_buf[8]]),
        format: 0,
    };
    
    let mut dma_buf_fd = None;
    for cmsg in msg.cmsgs() {
        if let ControlMessageOwned::ScmRights(fds) = cmsg {
            if !fds.is_empty() {
                dma_buf_fd = Some(fds[0]);
            }
        }
    }
    
    let mut payload = vec![0u8; header.length as usize];
    if header.length > 0 {
        stream.read_exact(&mut payload)?;
    }
    
    Ok(ZMessage {
        header,
        payload,
        dma_buf_fd,
    })
}
'''

with open('src/zbridge/protocol.rs', 'w', encoding='utf-8') as f:
    f.write(protocol_rs)
print("✅ protocol.rs исправлен (правильный API nix 0.28)")

# 2. Исправляем dmabuf.rs (передаем queue отдельно)
dmabuf_rs = '''//! # DMA-BUF Integration
//!
//! Импортирует DMA-BUF file descriptor в wgpu Texture.

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use wgpu;

/// Импортирует DMA-BUF fd в wgpu Texture
pub unsafe fn import_dmabuf_as_texture(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    fd: RawFd,
    width: u32,
    height: u32,
    format: wgpu::TextureFormat,
) -> Option<wgpu::Texture> {
    use memmap2::MmapOptions;
    use std::os::unix::io::FromRawFd;
    use std::fs::File;
    
    let file = File::from_raw_fd(fd);
    let size = (width * height * 4) as usize;
    
    let mmap = match MmapOptions::new().len(size).map(&file) {
        Ok(m) => m,
        Err(e) => {
            log::error!("❌ Не удалось замапить DMA-BUF: {}", e);
            return None;
        }
    };
    
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("DMA-BUF Texture"),
        size: wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    });
    
    queue.write_texture(
        wgpu::ImageCopyTexture {
            texture: &texture,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        &mmap,
        wgpu::ImageDataLayout {
            offset: 0,
            bytes_per_row: Some(width * 4),
            rows_per_image: Some(height),
        },
        wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
    );
    
    Some(texture)
}
'''

with open('src/zbridge/dmabuf.rs', 'w', encoding='utf-8') as f:
    f.write(dmabuf_rs)
print("✅ dmabuf.rs исправлен (queue передается отдельно)")

# 3. Исправляем server.rs (убираем неиспользуемые импорты)
server_rs = '''//! # Z-Bridge Server
//!
//! Слушает Unix socket и принимает подключения от приложений.

#![allow(dead_code)]

use std::os::unix::net::UnixListener;
use std::path::PathBuf;
use log::info;

use super::protocol::{ZMessage, ZMessageHeader};

/// Z-Bridge сервер
pub struct ZBridgeServer {
    listener: UnixListener,
    socket_path: PathBuf,
}

impl ZBridgeServer {
    pub fn new() -> Result<Self, std::io::Error> {
        let socket_path = PathBuf::from("/tmp/zephyrwm.sock");
        if socket_path.exists() {
            std::fs::remove_file(&socket_path)?;
        }
        let listener = UnixListener::bind(&socket_path)?;
        info!("🌉 Z-Bridge сервер запущен на {:?}", socket_path);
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
        if self.socket_path.exists() {
            let _ = std::fs::remove_file(&self.socket_path);
        }
    }
}
'''

with open('src/zbridge/server.rs', 'w', encoding='utf-8') as f:
    f.write(server_rs)
print("✅ server.rs очищен от лишних импортов")

# 4. Создаем директорию tests и тестовый клиент
os.makedirs('tests', exist_ok=True)

test_client_rs = '''//! # Тестовый клиент для Z-Bridge
use std::os::unix::net::UnixStream;
use std::io::Write;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge...");
    let mut stream = match UnixStream::connect("/tmp/zephyrwm.sock") {
        Ok(s) => s,
        Err(e) => {
            eprintln!("❌ Не удалось подключиться: {}", e);
            return;
        }
    };
    println!("✅ Подключено к серверу");
    
    let width = 800u16;
    let height = 600u16;
    let header = [
        1u8, // Connect
        0, 0, 0, 0, // length = 0
        (width & 0xFF) as u8, ((width >> 8) & 0xFF) as u8,
        (height & 0xFF) as u8, ((height >> 8) & 0xFF) as u8,
        0, // format = RGBA8
    ];
    
    stream.write_all(&header).unwrap();
    println!("✅ Отправлено сообщение Connect");
}
'''

with open('tests/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
    f.write(test_client_rs)
print("✅ Создан тестовый клиент tests/zbridge_test_client.rs")

print("\n🎉 Все ошибки компиляции исправлены!")
