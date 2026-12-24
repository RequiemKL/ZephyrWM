//! # Config Module
//!
//! Загрузка настроек из ~/.config/zephyrwm/config.toml

use serde::Deserialize;
use std::path::PathBuf;

#[derive(Debug, Deserialize, Clone)]
pub struct Config {
    pub player: PlayerConfig,
    pub keybinds: KeybindsConfig,
    pub window: WindowConfig,
}

#[derive(Debug, Deserialize, Clone)]
pub struct PlayerConfig {
    pub mouse_sensitivity: f32,
    pub fov: f32,
    pub move_speed: f32,
    pub jump_force: f32,
    pub gravity: f32,
    /// Разрешить движение (WASD) в режиме Pointer (обычный курсор)
    pub allow_movement_in_pointer: bool,
}

#[derive(Debug, Deserialize, Clone)]
pub struct KeybindsConfig {
    pub toggle_pointer: String,
    pub toggle_flying: String,
    pub forward: String,
    pub backward: String,
    pub left: String,
    pub right: String,
    pub jump: String,
    pub crouch: String,
    pub fly_up: String,
    pub fly_down: String,
}

impl Config {
    pub fn load() -> Self {
        let config_path = Self::get_config_path();
        
        if config_path.exists() {
            match std::fs::read_to_string(&config_path) {
                Ok(content) => {
                    match toml::from_str(&content) {
                        Ok(config) => {
                            log::info!("📜 Конфиг загружен из {:?}", config_path);
                            return config;
                        }
                        Err(e) => {
                            log::warn!("⚠️ Ошибка парсинга конфига: {}", e);
                        }
                    }
                }
                Err(e) => {
                    log::warn!("⚠️ Не удалось прочитать конфиг: {}", e);
                }
            }
        } else {
            log::info!("📜 Конфиг не найден, создаём дефолтный...");
            Self::create_default_config(&config_path);
        }
        
        Self::default()
    }
    
    fn get_config_path() -> PathBuf {
        let mut path = dirs::config_dir().unwrap_or_else(|| PathBuf::from("."));
        path.push("zephyrwm");
        path.push("config.toml");
        path
    }
    
    fn create_default_config(path: &PathBuf) {
        let default_config = r#"[player]
mouse_sensitivity = 0.002
fov = 75.0
move_speed = 5.0
jump_force = 8.0
gravity = 9.8
allow_movement_in_pointer = true

[keybinds]
toggle_pointer = "Tab"
toggle_flying = "V"
forward = "W"
backward = "S"
left = "A"
right = "D"
jump = "Space"
crouch = "LeftCtrl"
fly_up = "Space"
fly_down = "LeftShift"

[window.chrome]
border_thickness = 2.0
corner_radius = 12.0
glow_radius = 8.0
theme = "default"

[[window.chrome.toolbars]]
position = "top"
size = 36
alignment = "space-between"

[[window.chrome.toolbars.items]]
type = "text"
content = "$WINDOW_TITLE"
color = [1.0, 1.0, 1.0, 1.0]

[[window.chrome.toolbars.items]]
type = "sdf_button"
shape = "circle_with_cross"
color = [0.9, 0.2, 0.2, 1.0]
hover_color = [1.0, 0.3, 0.3, 1.0]
action = "close"
tooltip = "Close window"
"#;
        
        if let Some(parent) = path.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let _ = std::fs::write(path, default_config);
    }
}

/// Простой парсер строковых клавиш в winit::keyboard::KeyCode
pub fn parse_keycode(key_str: &str) -> Option<winit::keyboard::KeyCode> {
    use winit::keyboard::KeyCode;
    match key_str.to_uppercase().as_str() {
        "W" => Some(KeyCode::KeyW),
        "S" => Some(KeyCode::KeyS),
        "A" => Some(KeyCode::KeyA),
        "D" => Some(KeyCode::KeyD),
        "SPACE" => Some(KeyCode::Space),
        "LEFTCTRL" => Some(KeyCode::ControlLeft),
        "LEFTSHIFT" => Some(KeyCode::ShiftLeft),
        "TAB" => Some(KeyCode::Tab),
        "V" => Some(KeyCode::KeyV),
        "F1" => Some(KeyCode::F1),
        "ESCAPE" => Some(KeyCode::Escape),
        _ => None,
    }
}


/// Конфигурация окна
#[derive(Debug, Deserialize, Clone)]
pub struct WindowConfig {
    pub chrome: ChromeConfig,
}

/// Конфигурация chrome (рамка + toolbars)
#[derive(Debug, Deserialize, Clone)]
#[allow(dead_code)]
pub struct ChromeConfig {
    pub border_thickness: f32,
    pub corner_radius: f32,
    pub glow_radius: f32,
    pub theme: String,
    #[serde(default)]
    pub toolbars: Vec<ToolbarConfig>,
}

/// Конфигурация toolbar
#[derive(Debug, Deserialize, Clone)]
pub struct ToolbarConfig {
    pub position: String,
    pub size: f32,
    #[serde(default = "default_alignment")]
    pub alignment: String,
    #[serde(default)]
    pub items: Vec<ToolbarItemConfig>,
}

fn default_alignment() -> String {
    "start".to_string()
}

/// Конфигурация элемента toolbar
#[derive(Debug, Deserialize, Clone)]
#[serde(tag = "type")]
pub enum ToolbarItemConfig {
    #[serde(rename = "sdf_button")]
    SdfButton {
        shape: String,
        color: [f32; 4],
        hover_color: Option<[f32; 4]>,
        action: String,
        tooltip: Option<String>,
        #[serde(default)]
        offset_x: f32,
        #[serde(default)]
        offset_y: f32,
        #[serde(default = "default_visible_if")]
        visible_if: String,
    },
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
    #[serde(rename = "spacer")]
    Spacer {
        size: f32,
    },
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

impl Default for Config {
    fn default() -> Self {
        Self {
            player: PlayerConfig {
                mouse_sensitivity: 0.002,
                fov: 75.0,
                move_speed: 5.0,
                jump_force: 8.0,
                gravity: 9.8,
                allow_movement_in_pointer: true,
            },
            keybinds: KeybindsConfig {
                toggle_pointer: "Tab".to_string(),
                toggle_flying: "V".to_string(),
                forward: "W".to_string(),
                backward: "S".to_string(),
                left: "A".to_string(),
                right: "D".to_string(),
                jump: "Space".to_string(),
                crouch: "LeftCtrl".to_string(),
                fly_up: "Space".to_string(),
                fly_down: "LeftShift".to_string(),
            },
            window: WindowConfig {
                chrome: ChromeConfig {
                    border_thickness: 2.0,
                    corner_radius: 12.0,
                    glow_radius: 8.0,
                    theme: "default".to_string(),
                    toolbars: vec![
                        ToolbarConfig {
                            position: "top".to_string(),
                            size: 36.0,
                            alignment: "space-between".to_string(),
                            items: vec![
                                ToolbarItemConfig::Text {
                                    content: "$WINDOW_TITLE".to_string(),
                                    color: Some([1.0, 1.0, 1.0, 1.0]),
                                    offset_x: 0.0,
                                    offset_y: 0.0,
                                    visible_if: "true".to_string(),
                                },
                                ToolbarItemConfig::SdfButton {
                                    shape: "circle_with_cross".to_string(),
                                    color: [0.9, 0.2, 0.2, 1.0],
                                    hover_color: Some([1.0, 0.3, 0.3, 1.0]),
                                    action: "close".to_string(),
                                    tooltip: Some("Close window".to_string()),
                                    offset_x: 0.0,
                                    offset_y: 0.0,
                                    visible_if: "true".to_string(),
                                },
                            ],
                        },
                    ],
                },
            },
        }
    }
}
