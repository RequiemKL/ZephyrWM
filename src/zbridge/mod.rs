//! # Z-Bridge Module
//!
//! IPC-сервер для приема приложений через DMA-BUF.
//! Протокол: бинарный, Unix domain sockets.

#![allow(dead_code)]
#![allow(unused_imports)]

pub mod server;
pub mod protocol;
pub mod client;
pub mod dmabuf;
pub mod dmabuf_import;

// Экспортируем для использования в других модулях
pub use server::ZBridgeServer;
pub use protocol::{ZMessage, ZMessageType, send_message_with_fd, recv_message_with_fd};
pub use dmabuf::import_dmabuf_as_texture;
