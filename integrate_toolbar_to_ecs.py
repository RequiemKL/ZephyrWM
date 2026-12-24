print("🔧 Привязываем toolbars из конфига к ECS...\n")

# 1. Добавляем From-impls в toolbar/item.rs для конвертации конфига в ECS
with open('src/toolbar/item.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем импорт crate::config
if 'use crate::config::' not in content:
    content = content.replace(
        '//! # Toolbar Items\n//!\n//! Элементы панели инструментов.\n',
        '//! # Toolbar Items\n//!\n//! Элементы панели инструментов.\n\nuse crate::config::{ToolbarConfig, ToolbarItemConfig};\n'
    )

# Добавляем From-impls в конец файла
from_impls = '''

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
'''

if 'impl From<ToolbarConfig>' not in content:
    content += from_impls
    with open('src/toolbar/item.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлены From-impls для конвертации конфига → ECS")

# 2. Обновляем app.rs — привязываем toolbars к ECS сущности
with open('src/app.rs', 'r', encoding='utf-8') as f:
    content = f.read()

# Добавляем импорт toolbar
if 'use crate::toolbar::' not in content:
    content = content.replace(
        'use crate::chrome::{BorderConfig, GlowConfig, WindowBorder, GlowEffect};',
        'use crate::chrome::{BorderConfig, GlowConfig, WindowBorder, GlowEffect};\nuse crate::toolbar::Toolbar;'
    )

# Обновляем создание ECS сущности — добавляем toolbars из конфига
old_spawn = '''            let entity = self.world.spawn((transform.clone(), surface.clone(), border, glow));
            self.test_window_entity = Some(entity);'''

new_spawn = '''            // 🆕 Создаём toolbars из конфига
            let toolbars: Vec<Toolbar> = self.config.window.chrome.toolbars
                .clone()
                .into_iter()
                .map(Toolbar::from)
                .collect();
            
            log::info!("🎛️ Создано {} toolbar(s) для окна", toolbars.len());
            
            let entity = self.world.spawn((transform.clone(), surface.clone(), border, glow, toolbars));
            self.test_window_entity = Some(entity);'''

if old_spawn in content:
    content = content.replace(old_spawn, new_spawn)
    with open('src/app.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ app.rs обновлён: toolbars из конфига привязаны к ECS сущности")
else:
    print("⚠️ Блок spawn не найден, проверь вручную")

print("\n🎉 Toolbars теперь живут в ECS!")
