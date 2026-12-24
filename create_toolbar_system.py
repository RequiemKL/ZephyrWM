import os

print("🔧 Создаём Toolbar System с нуля...\n")

# Создаём модуль toolbar
os.makedirs('src/toolbar', exist_ok=True)

# 1. Основной модуль toolbar
with open('src/toolbar/mod.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Toolbar System
//!
//! Кастомизируемые панели инструментов для окон ZephyrWM.

pub mod item;
pub mod action;

pub use item::{Toolbar, ToolbarItem, ToolbarPosition, ToolbarAlignment};
pub use action::Action;
''')

# 2. Компоненты Toolbar и ToolbarItem
with open('src/toolbar/item.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Toolbar Items
//!
//! Элементы панели инструментов.

use super::action::Action;

/// Позиция toolbar относительно окна
#[derive(Clone, Copy, Debug, PartialEq, serde::Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum ToolbarPosition {
    Top,
    Bottom,
    Left,
    Right,
}

/// Выравнивание элементов внутри toolbar
#[derive(Clone, Copy, Debug, PartialEq, serde::Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum ToolbarAlignment {
    Start,
    Center,
    End,
    SpaceBetween,
}

/// Стиль toolbar
#[derive(Clone, Debug, serde::Deserialize)]
pub struct ToolbarStyle {
    pub background_color: [f32; 4],
    pub border_color: [f32; 4],
    pub border_thickness: f32,
}

impl Default for ToolbarStyle {
    fn default() -> Self {
        Self {
            background_color: [0.1, 0.1, 0.15, 0.95],
            border_color: [0.3, 0.3, 0.4, 1.0],
            border_thickness: 1.0,
        }
    }
}

/// Toolbar — панель инструментов
#[derive(Clone, Debug)]
pub struct Toolbar {
    pub position: ToolbarPosition,
    pub size: f32, // Высота для Top/Bottom, ширина для Left/Right
    pub alignment: ToolbarAlignment,
    pub items: Vec<ToolbarItem>,
    pub style: ToolbarStyle,
    pub visible: bool,
}

impl Toolbar {
    pub fn new(position: ToolbarPosition, size: f32) -> Self {
        Self {
            position,
            size,
            alignment: ToolbarAlignment::Start,
            items: Vec::new(),
            style: ToolbarStyle::default(),
            visible: true,
        }
    }
}

/// Тип элемента toolbar
#[derive(Clone, Debug, serde::Deserialize)]
#[serde(tag = "type")]
pub enum ToolbarItem {
    /// Геометрическая кнопка (SDF)
    #[serde(rename = "sdf_button")]
    SdfButton {
        shape: String, // "circle_with_cross", "circle", "square"
        color: [f32; 4],
        hover_color: Option<[f32; 4]>,
        action: String, // "close", "focus", "script:...", "ipc:..."
        tooltip: Option<String>,
        #[serde(default)]
        offset_x: f32,
        #[serde(default)]
        offset_y: f32,
        #[serde(default = "default_visible_if")]
        visible_if: String,
    },
    
    /// Текст
    #[serde(rename = "text")]
    Text {
        content: String,
        color: Option<[f32; 4]>,
        #[serde(default)]
        offset_x: f32,
        #[serde(default)]
        offset_y: f32,
        #[serde(default = "default_visible_if")]
        visible_if: String,
    },
    
    /// Отступ
    #[serde(rename = "spacer")]
    Spacer {
        size: f32,
    },
    
    /// Разделитель
    #[serde(rename = "separator")]
    Separator {
        color: Option<[f32; 4]>,
        #[serde(default)]
        offset_x: f32,
        #[serde(default)]
        offset_y: f32,
    },
}

fn default_visible_if() -> String {
    "true".to_string()
}

impl ToolbarItem {
    /// Проверяет, должен ли элемент быть видимым
    pub fn should_be_visible(&self, context: &ToolbarContext) -> bool {
        let condition = match self {
            ToolbarItem::SdfButton { visible_if, .. } => visible_if,
            ToolbarItem::Text { visible_if, .. } => visible_if,
            ToolbarItem::Spacer { .. } => return true,
            ToolbarItem::Separator { .. } => return true,
        };
        
        evaluate_condition(condition, context)
    }
}

/// Контекст для оценки условий
#[derive(Clone, Debug, Default)]
pub struct ToolbarContext {
    pub window_title: String,
    pub window_app_id: String,
    pub window_pid: String,
    pub workspace_name: String,
    pub focused: bool,
    // В будущем: time, date, battery, volume, etc.
}

/// Простой evaluator условий (в будущем можно расширить)
fn evaluate_condition(condition: &str, context: &ToolbarContext) -> bool {
    if condition == "true" {
        return true;
    }
    if condition == "false" {
        return false;
    }
    
    // Простая поддержка сравнений: "$VAR == 'value'"
    if condition.contains("==") {
        let parts: Vec<&str> = condition.split("==").collect();
        if parts.len() == 2 {
            let var = parts[0].trim();
            let value = parts[1].trim().trim_matches('\'');
            
            let actual_value = match var {
                "$WINDOW_TITLE" => &context.window_title,
                "$WINDOW_APP_ID" => &context.window_app_id,
                "$WINDOW_PID" => &context.window_pid,
                "$WORKSPACE_NAME" => &context.workspace_name,
                "$FOCUSED" => if context.focused { "true" } else { "false" },
                _ => return false,
            };
            
            return actual_value == value;
        }
    }
    
    false
}
''')

# 3. Actions
with open('src/toolbar/action.rs', 'w', encoding='utf-8') as f:
    f.write('''//! # Toolbar Actions
//!
//! Действия, которые могут выполнять кнопки toolbar.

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
''')

print("✅ Создан модуль toolbar (item.rs, action.rs)")

# 4. Добавляем toolbar в main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'mod toolbar;' not in content:
    content = content.replace(
        'mod chrome;',
        'mod chrome;\nmod toolbar;  // 🆕 Кастомизируемые панели инструментов'
    )
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлен mod toolbar в main.rs")

print("\n🎉 Toolbar System создана!")
print("📦 Следующий шаг: обновить config.rs для парсинга toolbar конфига")
