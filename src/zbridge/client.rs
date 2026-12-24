//! # Тестовый Z-Bridge клиент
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
