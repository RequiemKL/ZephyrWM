print("🔧 Исправляем обработку EOF (клиент закрыл сокет)...\n")

# 1. Исправляем protocol.rs — добавляем проверку на 0 байт
protocol_rs_new = '''//! # Бинарный протокол Z-моста

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use std::io::{IoSlice, IoSliceMut, Read, Error, ErrorKind};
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
    let (bytes_read, dma_buf_fd) = {
        let msg = recvmsg::<()>(fd, &mut iov, Some(&mut cmsg_space), MsgFlags::empty())?;
        
        // 🆕 КРИТИЧЕСКАЯ ПРОВЕРКА: если recvmsg вернул 0 байт — клиент закрыл сокет
        if msg.bytes == 0 {
            return Err(Error::new(ErrorKind::UnexpectedEof, "Client disconnected (EOF)"));
        }
        
        let mut fd_opt = None;
        for cmsg in msg.cmsgs() {
            if let ControlMessageOwned::ScmRights(fds) = cmsg {
                if !fds.is_empty() {
                    fd_opt = Some(fds[0]);
                }
            }
        }
        (msg.bytes, fd_opt)
    };
    
    // Проверяем, что прочитали ровно 9 байт заголовка
    if bytes_read < 9 {
        return Err(Error::new(
            ErrorKind::InvalidData,
            format!("Incomplete header: read {} bytes, expected 9", bytes_read)
        ));
    }
    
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
    f.write(protocol_rs_new)
print("✅ protocol.rs: добавлена проверка EOF (0 байт = клиент отключился)")

# 2. Обновляем main.rs — более чистый лог при отключении
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Меняем обработку ошибки чтения
old_err = '''                                    Err(e) => {
                                        log::error!("❌ Ошибка чтения сообщения: {}", e);
                                        break;
                                    }'''

new_err = '''                                    Err(e) => {
                                        if e.kind() == std::io::ErrorKind::UnexpectedEof {
                                            log::info!("👋 Клиент закрыл соединение");
                                        } else {
                                            log::error!("❌ Ошибка чтения сообщения: {}", e);
                                        }
                                        break;
                                    }'''

if old_err in content:
    content = content.replace(old_err, new_err)
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ main.rs: улучшена обработка EOF")

print("\n🎉 Исправлено! Теперь сервер корректно обрабатывает отключение клиента.")
