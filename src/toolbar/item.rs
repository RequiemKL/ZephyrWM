//! # Toolbar Items
//!
//! Элементы панели инструментов.

#![allow(dead_code)]

use crate::config::{ToolbarConfig, ToolbarItemConfig};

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


// ============================================
// Конвертация из конфига в ECS компоненты
// ============================================

impl From<ToolbarConfig> for Toolbar {
    fn from(config: ToolbarConfig) -> Self {
        let position = match config.position.to_lowercase().as_str() {
            "top" => ToolbarPosition::Top,
            "bottom" => ToolbarPosition::Bottom,
            "left" => ToolbarPosition::Left,
            "right" => ToolbarPosition::Right,
            _ => ToolbarPosition::Top,
        };
        
        let alignment = match config.alignment.to_lowercase().as_str() {
            "start" => ToolbarAlignment::Start,
            "center" => ToolbarAlignment::Center,
            "end" => ToolbarAlignment::End,
            "space-between" => ToolbarAlignment::SpaceBetween,
            _ => ToolbarAlignment::Start,
        };
        
        let items = config.items.into_iter().map(ToolbarItem::from).collect();
        
        Self {
            position,
            size: config.size,
            alignment,
            items,
            style: ToolbarStyle::default(),
            visible: true,
        }
    }
}

impl From<ToolbarItemConfig> for ToolbarItem {
    fn from(config: ToolbarItemConfig) -> Self {
        match config {
            ToolbarItemConfig::SdfButton {
                shape, color, hover_color, action, tooltip, offset_x, offset_y, visible_if,
            } => ToolbarItem::SdfButton {
                shape, color, hover_color, action, tooltip, offset_x, offset_y, visible_if,
            },
            ToolbarItemConfig::Text {
                content, color, offset_x, offset_y, visible_if,
            } => ToolbarItem::Text {
                content, color, offset_x, offset_y, visible_if,
            },
            ToolbarItemConfig::Spacer { size } => ToolbarItem::Spacer { size },
            ToolbarItemConfig::Separator { color, offset_x, offset_y } => {
                ToolbarItem::Separator { color, offset_x, offset_y }
            }
        }
    }
}
