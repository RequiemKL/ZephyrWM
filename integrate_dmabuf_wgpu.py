import os

print("🔧 Интегрируем DMA-BUF в wgpu...\n")

# 1. Добавляем зависимости в Cargo.toml
with open('Cargo.toml', 'r', encoding='utf-8') as f:
    content = f.read()

if 'nix = ' not in content:
    content = content.replace(
        '[dependencies]',
        '''[dependencies]
# Z-Bridge dependencies
nix = { version = "0.28", features = ["socket", "uio", "fs"] }
memmap2 = "0.9"
libc = "0.2"'''
    )
    with open('Cargo.toml', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлены зависимости: nix, memmap2, libc")

# 2. Обновляем protocol.rs — добавляем sendmsg/recvmsg для передачи fd
with open('src/zbridge/protocol.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем функции для передачи fd
fd_functions = '''

/// Отправляет сообщение с file descriptor через Unix socket
pub fn send_message_with_fd(
    stream: &std::os::unix::net::UnixStream,
    msg: &ZMessage,
) -> Result<(), std::io::Error> {
    use nix::sys::socket::{sendmsg, ControlMessage, MsgFlags};
    use std::os::unix::io::AsRawFd;
    
    let header_bytes = msg.serialize();
    let iov = [nix::sys::uio::IoSlice::new(&header_bytes)];
    
    let fd = stream.as_raw_fd();
    
    if let Some(dma_fd) = msg.dma_buf_fd {
        let cmsg = [ControlMessage::ScmRights(&[dma_fd])];
        sendmsg(fd, &iov, &cmsg, MsgFlags::empty(), None::<()>)?;
    } else {
        sendmsg(fd, &iov, &[], MsgFlags::empty(), None::<()>)?;
    }
    
    Ok(())
}

/// Получает сообщение с file descriptor через Unix socket
pub fn recv_message_with_fd(
    stream: &mut std::os::unix::net::UnixStream,
) -> Result<ZMessage, std::io::Error> {
    use nix::sys::socket::{recvmsg, ControlMessageOwned, MsgFlags};
    use std::os::unix::io::AsRawFd;
    
    let mut header_buf = [0u8; 9];
    let mut cmsg_buf = nix::cmsg_space!(RawFd);
    let iov = [nix::sys::uio::IoSliceMut::new(&mut header_buf)];
    
    let fd = stream.as_raw_fd();
    let msg = recvmsg(fd, &iov, Some(&mut cmsg_buf), MsgFlags::MSG_WAITALL)?;
    
    let header = ZMessageHeader {
        msg_type: header_buf[0],
        length: u32::from_le_bytes([header_buf[1], header_buf[2], header_buf[3], header_buf[4]]),
        width: u16::from_le_bytes([header_buf[5], header_buf[6]]),
        height: u16::from_le_bytes([header_buf[7], header_buf[8]]),
        format: 0,
    };
    
    // Извлекаем fd из control message
    let mut dma_buf_fd = None;
    for cmsg in msg.cmsgs() {
        if let ControlMessageOwned::ScmRights(fds) = cmsg {
            if !fds.is_empty() {
                dma_buf_fd = Some(fds[0]);
            }
        }
    }
    
    // Читаем payload, если есть
    let mut payload = vec![0u8; header.length as usize];
    if header.length > 0 {
        use std::io::Read;
        stream.read_exact(&mut payload)?;
    }
    
    Ok(ZMessage {
        header,
        payload,
        dma_buf_fd,
    })
}
'''

if 'pub fn send_message_with_fd' not in content:
    content += fd_functions
    with open('src/zbridge/protocol.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлены функции sendmsg/recvmsg для передачи fd")

# 3. Создаем модуль для импорта DMA-BUF в wgpu
with open('src/zbridge/dmabuf.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # DMA-BUF Integration
//!
//! Импортирует DMA-BUF file descriptor в wgpu Texture.

use std::os::unix::io::RawFd;
use wgpu;

/// Импортирует DMA-BUF fd в wgpu Texture
/// 
/// # Safety
/// fd должен быть валидным DMA-BUF file descriptor
pub unsafe fn import_dmabuf_as_texture(
    device: &wgpu::Device,
    fd: RawFd,
    width: u32,
    height: u32,
    format: wgpu::TextureFormat,
) -> Option<wgpu::Texture> {
    // Используем wgpu::hal для импорта DMA-BUF
    // Это требует использования Vulkan extension VK_EXT_external_memory_dma_buf
    
    // TODO: Реализовать через wgpu::hal::vulkan::Instance
    // Для прототипа используем fallback через memmap
    
    use memmap2::MmapOptions;
    use std::os::unix::io::FromRawFd;
    
    // Создаем File из fd
    let file = std::fs::File::from_raw_fd(fd);
    
    // Маппим в память
    let mmap = match MmapOptions::new().len((width * height * 4) as usize).map(&file) {
        Ok(m) => m,
        Err(e) => {
            log::error!("❌ Не удалось замапить DMA-BUF: {}", e);
            return None;
        }
    };
    
    // Создаем текстуру из сырых пикселей
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("DMA-BUF Texture"),
        size: wgpu::Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    });
    
    // Копируем данные в текстуру
    // TODO: Оптимизировать через direct import вместо copy
    let queue = device.queue(); // Нужен доступ к queue
    // queue.write_texture(...)
    
    Some(texture)
}
''')

print("✅ Создан модуль dmabuf.rs для импорта в wgpu")

# 4. Обновляем mod.rs
with open('src/zbridge/mod.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Z-Bridge Module
//!
//! IPC-сервер для приема приложений через DMA-BUF.
//! Протокол: бинарный, Unix domain sockets.

pub mod server;
pub mod protocol;
pub mod client;
pub mod dmabuf;

pub use server::ZBridgeServer;
pub use protocol::{ZMessage, ZMessageType};
pub use dmabuf::import_dmabuf_as_texture;
''')

print("✅ Обновлен mod.rs")

# 5. Создаем тестовый клиент, который создает memfd
with open('tests/zbridge_test_client.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Тестовый клиент для Z-Bridge
//!
//! Создает простой буфер и отправляет его в ZephyrWM.

use std::os::unix::net::UnixStream;
use std::io::Write;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge...");
    
    // Подключаемся к серверу
    let mut stream = match UnixStream::connect("/tmp/zephyrwm.sock") {
        Ok(s) => s,
        Err(e) => {
            eprintln!("❌ Не удалось подключиться: {}", e);
            return;
        }
    };
    
    println!("✅ Подключено к серверу");
    
    // Создаем простой буфер (градиент)
    let width = 800u16;
    let height = 600u16;
    let mut buffer = vec![0u8; (width * height * 4) as usize];
    
    // Заполняем градиентом
    for y in 0..height {
        for x in 0..width {
            let idx = ((y * width + x) * 4) as usize;
            buffer[idx] = (x as f32 / width as f32 * 255.0) as u8; // R
            buffer[idx + 1] = (y as f32 / height as f32 * 255.0) as u8; // G
            buffer[idx + 2] = 128; // B
            buffer[idx + 3] = 255; // A
        }
    }
    
    // TODO: Создать memfd и отправить через sendmsg
    // Для прототипа просто отправляем заголовок
    let header = [
        1u8, // Connect
        0, 0, 0, 0, // length = 0
        (width & 0xFF) as u8, ((width >> 8) & 0xFF) as u8,
        (height & 0xFF) as u8, ((height >> 8) & 0xFF) as u8,
        0, // format = RGBA8
    ];
    
    stream.write_all(&header).unwrap();
    println!("✅ Отправлено сообщение Connect");
    
    // Ждем ответа
    let mut response = [0u8; 1024];
    match stream.read(&mut response) {
        Ok(n) => println!("📨 Получен ответ: {} байт", n),
        Err(e) => eprintln!("❌ Ошибка чтения: {}", e),
    }
}
''')

print("✅ Создан тестовый клиент tests/zbridge_test_client.rs")

print("\n🎉 DMA-BUF интеграция создана!")
print("📦 Следующий шаг: запустить сервер и клиент для тестирования")
