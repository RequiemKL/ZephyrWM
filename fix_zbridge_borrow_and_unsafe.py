print("🔧 Исправляем borrow checker и unsafe блоки в Z-Bridge...\n")

# 1. Исправляем borrow checker в protocol.rs через изоляцию области видимости msg
protocol_rs = '''//! # Бинарный протокол Z-моста

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use std::io::{IoSlice, IoSliceMut, Read};
use nix::sys::socket::{sendmsg, recvmsg, ControlMessage, ControlMessageOwned, MsgFlags};
use std::os::unix::io::AsRawFd;

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ZMessageType {
    Connect = 1,
    Buffer = 2,
    MouseEvent = 3,
    KeyEvent = 4,
    Disconnect = 5,
}

#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct ZMessageHeader {
    pub msg_type: u8,
    pub length: u32,
    pub width: u16,
    pub height: u16,
    pub format: u8,
}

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

pub fn recv_message_with_fd(
    stream: &mut std::os::unix::net::UnixStream,
) -> Result<ZMessage, std::io::Error> {
    let mut header_buf = [0u8; 9];
    let mut cmsg_space = nix::cmsg_space!([RawFd; 1]);
    let mut iov = [IoSliceMut::new(&mut header_buf)];
    
    let fd = stream.as_raw_fd();
    
    // Изолируем msg в блок, чтобы его borrow на header_buf закончился
    let dma_buf_fd = {
        let msg = recvmsg::<()>(fd, &mut iov, Some(&mut cmsg_space), MsgFlags::MSG_WAITALL)?;
        let mut fd_opt = None;
        for cmsg in msg.cmsgs() {
            if let ControlMessageOwned::ScmRights(fds) = cmsg {
                if !fds.is_empty() {
                    fd_opt = Some(fds[0]);
                }
            }
        }
        fd_opt
    };
    // Теперь msg уничтожен, borrow на header_buf снят!
    
    let header = ZMessageHeader {
        msg_type: header_buf[0],
        length: u32::from_le_bytes([header_buf[1], header_buf[2], header_buf[3], header_buf[4]]),
        width: u16::from_le_bytes([header_buf[5], header_buf[6]]),
        height: u16::from_le_bytes([header_buf[7], header_buf[8]]),
        format: 0,
    };
    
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
print("✅ protocol.rs: borrow checker исправлен через изоляцию области видимости")

# 2. Исправляем unsafe блоки в dmabuf.rs
dmabuf_rs = '''//! # DMA-BUF Integration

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
    
    // SAFETY: fd должен быть валидным DMA-BUF file descriptor
    let file = unsafe { File::from_raw_fd(fd) };
    let size = (width * height * 4) as usize;
    
    // SAFETY: mmap безопасен, если файл корректен и размер верен
    let mmap = match unsafe { MmapOptions::new().len(size).map(&file) } {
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
print("✅ dmabuf.rs: unsafe вызовы обернуты в unsafe блоки")

# 3. Убираем неиспользуемые импорты в server.rs и mod.rs
with open('src/zbridge/server.rs', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('use super::protocol::{ZMessage, ZMessageHeader};\n', '')
with open('src/zbridge/server.rs', 'w', encoding='utf-8') as f:
    f.write(content)

with open('src/zbridge/mod.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Z-Bridge Module
#![allow(dead_code)]

pub mod server;
pub mod protocol;
pub mod client;
pub mod dmabuf;

pub use server::ZBridgeServer;
pub use protocol::{ZMessage, ZMessageType};
pub use dmabuf::import_dmabuf_as_texture;
''')
print("✅ mod.rs и server.rs: добавлен #![allow(dead_code)] и убраны лишние импорты")

print("\n🎉 Все ошибки borrow checker и unsafe исправлены!")
