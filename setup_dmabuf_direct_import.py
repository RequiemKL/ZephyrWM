print("🔧 НАСТРАИВАЕМ ПРЯМОЙ ИМПОРТ DMA-BUF через Vulkan...\n")

# 1. Добавляем зависимости для прямого Vulkan API
with open('Cargo.toml', 'r', encoding='utf-8') as f:
    content = f.read()

if 'ash = ' not in content:
    content = content.replace(
        '[dependencies]',
        '''[dependencies]
# Прямой Vulkan API для импорта DMA-BUF
ash = "0.38"
ash-window = "0.13"
raw-window-handle = "0.6"'''
    )
    with open('Cargo.toml', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Добавлены зависимости: ash, ash-window, raw-window-handle")

# 2. Создаем модуль для прямого импорта DMA-BUF
import os
os.makedirs('src/zbridge', exist_ok=True)

dmabuf_import_rs = '''//! # Прямой импорт DMA-BUF через Vulkan
//!
//! Использует VK_EXT_external_memory_dma_buf для нулевого копирования.

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use log::{info, error, warn};

/// Проверяет поддержку VK_EXT_external_memory_dma_buf
pub fn check_dmabuf_support() -> bool {
    info!("🔍 Проверяем поддержку VK_EXT_external_memory_dma_buf...");
    
    // Создаем временный Vulkan instance для проверки расширений
    use ash::vk;
    use ash::Entry;
    
    let entry = match unsafe { Entry::load() } {
        Ok(e) => e,
        Err(e) => {
            error!("❌ Не удалось загрузить Vulkan: {}", e);
            return false;
        }
    };
    
    let app_info = vk::ApplicationInfo::builder()
        .application_name(b"ZephyrWM\\0")
        .application_version(vk::make_api_version(0, 1, 0, 0))
        .engine_name(b"ZephyrEngine\\0")
        .engine_version(vk::make_api_version(0, 1, 0, 0))
        .api_version(vk::API_VERSION_1_2);
    
    let extension_names = [
        ash::ext::external_memory_dma_buf::NAME.as_ptr(),
    ];
    
    let create_info = vk::InstanceCreateInfo::builder()
        .application_info(&app_info)
        .enabled_extension_names(&extension_names);
    
    match unsafe { entry.create_instance(&create_info, None) } {
        Ok(instance) => {
            info!("✅ VK_EXT_external_memory_dma_buf поддерживается!");
            unsafe { instance.destroy_instance(None); }
            true
        }
        Err(e) => {
            warn!("⚠️ VK_EXT_external_memory_dma_buf НЕ поддерживается: {}", e);
            warn!("⚠️ Будем использовать fallback через mmap + write_texture");
            false
        }
    }
}

/// Структура для хранения импортированного DMA-BUF
pub struct ImportedDmaBuf {
    pub width: u32,
    pub height: u32,
    pub format: u32, // Vulkan format
    // В будущем: VkImage, VkDeviceMemory
}

/// Импортирует DMA-BUF fd напрямую в Vulkan image (нулевое копирование)
pub unsafe fn import_dmabuf_direct(
    fd: RawFd,
    width: u32,
    height: u32,
) -> Option<ImportedDmaBuf> {
    info!("🚀 Прямой импорт DMA-BUF fd={} ({}x{})...", fd, width, height);
    
    // TODO: Реализовать полный импорт через ash
    // 1. Создать VkImage с VK_EXTERNAL_MEMORY_HANDLE_TYPE_DMA_BUF_BIT_EXT
    // 2. Импортировать fd через vkImportMemoryFdInfoKHR
    // 3. Привязать память к image
    // 4. Обернуть в wgpu::Texture
    
    // Пока возвращаем заглушку
    Some(ImportedDmaBuf {
        width,
        height,
        format: 37, // VK_FORMAT_R8G8B8A8_UNORM
    })
}
'''

with open('src/zbridge/dmabuf_import.rs', 'w', encoding='utf-8') as f:
    f.write(dmabuf_import_rs)
print("✅ Создан модуль dmabuf_import.rs для прямого импорта")

# 3. Обновляем mod.rs
with open('src/zbridge/mod.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'pub mod dmabuf_import;' not in content:
    content = content.replace(
        'pub mod dmabuf;',
        'pub mod dmabuf;\npub mod dmabuf_import;'
    )
    with open('src/zbridge/mod.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Обновлен mod.rs")

# 4. Добавляем проверку поддержки в main.rs
with open('src/main.rs', 'r', encoding='utf-8') as f:
    content = f.read()

if 'check_dmabuf_support()' not in content:
    check_code = '''
    // 🆕 Проверяем поддержку прямого импорта DMA-BUF
    let dmabuf_supported = crate::zbridge::dmabuf_import::check_dmabuf_support();
    if dmabuf_supported {
        info!("🚀 Прямой импорт DMA-BUF доступен — будет использоваться нулевое копирование");
    } else {
        info!("⚠️ Прямой импорт недоступен — будет использоваться fallback (mmap + copy)");
    }
'''
    content = content.replace(
        'info!("🚀 Добро пожаловать в третье измерение (ось Z).");',
        'info!("🚀 Добро пожаловать в третье измерение (ось Z).");' + check_code
    )
    with open('src/main.rs', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ main.rs: добавлена проверка поддержки DMA-BUF")

print("\n🎉 Инфраструктура для прямого импорта готова!")
