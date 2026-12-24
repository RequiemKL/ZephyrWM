//! # Toolbar Actions
//!
//! Действия, которые могут выполнять кнопки toolbar.

#![allow(dead_code)]

/// Действие, выполняемое при клике на элемент toolbar
#[derive(Clone, Debug)]
pub enum Action {
    /// Закрыть окно
    Close,
    
    /// Переключить фокус
    ToggleFocus,
    
    /// Запустить shell-скрипт
    Script(String),
    
    /// IPC команда в ZephyrWM
    Ipc(String),
}

impl Action {
    /// Парсит строку в Action
    pub fn from_string(s: &str) -> Self {
        match s {
            "close" => Action::Close,
            "focus" => Action::ToggleFocus,
            s if s.starts_with("script:") => Action::Script(s[7..].to_string()),
            s if s.starts_with("ipc:") => Action::Ipc(s[4..].to_string()),
            _ => Action::Script(s.to_string()), // По умолчанию — скрипт
        }
    }
    
    /// Выполняет действие
    pub fn execute(&self) {
        match self {
            Action::Close => {
                log::info!("🔴 Action: Close window");
                // В будущем: отправить событие закрытия в ECS
            }
            Action::ToggleFocus => {
                log::info!("🎯 Action: Toggle focus");
                // В будущем: переключить фокус в ECS
            }
            Action::Script(cmd) => {
                log::info!("📜 Action: Execute script: {}", cmd);
                // В будущем: запустить процесс
                // std::process::Command::new("sh").arg("-c").arg(cmd).spawn();
            }
            Action::Ipc(cmd) => {
                log::info!("🔌 Action: IPC command: {}", cmd);
                // В будущем: отправить IPC команду
            }
        }
    }
}
