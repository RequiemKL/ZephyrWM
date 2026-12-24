print("🔧 Обновляем config.rs для парсинга toolbar конфига...\n")

# 1. Обновляем config.rs — добавляем секцию window.chrome.toolbars
with open('src/config.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим конец файла и добавляем новые структуры перед impl Default for Config
insertion_point = content.find('impl Default for Config {')

if insertion_point != -1:
    new_structures = '''
/// Конфигурация окна
#[derive(Debug, Deserialize, Clone)]
pub struct WindowConfig {
    pub chrome: ChromeConfig,
}

/// Конфигурация chrome (рамка + toolbars)
#[derive(Debug, Deserialize, Clone)]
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

'''
    
    content = content[:insertion_point] + new_structures + content[insertion_point:]
    
    # Обновляем структуру Config
    content = content.replace(
        '''pub struct Config {
    pub player: PlayerConfig,
    pub keybinds: KeybindsConfig,
}''',
        '''pub struct Config {
    pub player: PlayerConfig,
    pub keybinds: KeybindsConfig,
    pub window: WindowConfig,
}'''
    )
    
    # Обновляем Default для Config
    content = content.replace(
        '''            keybinds: KeybindsConfig {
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
        }''',
        '''            keybinds: KeybindsConfig {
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
        }'''
    )
    
    # Обновляем TOML шаблон
    content = content.replace(
        '''fly_up = "Space"
fly_down = "LeftShift"
"#;''',
        '''fly_up = "Space"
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
"#;'''
    )
    
    with open('src/config.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ config.rs обновлён (добавлены WindowConfig, ChromeConfig, ToolbarConfig)")

print("\n🎉 Конфиг готов к парсингу toolbars!")
