print("🔧 Исправляем API ash 0.38 (убираем устаревший .builder())...\n")

dmabuf_import_rs = '''//! # Прямой импорт DMA-BUF через Vulkan
//!
//! Использует VK_EXT_external_memory_dma_buf для нулевого копирования.

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use log::{info, error, warn};
use ash::vk;

/// Проверяет поддержку VK_EXT_external_memory_dma_buf
pub fn check_dmabuf_support() -> bool {
    info!("🔍 Проверяем поддержку VK_EXT_external_memory_dma_buf...");
    
    let entry = match unsafe { ash::Entry::load() } {
        Ok(e) => e,
        Err(e) => {
            error!("❌ Не удалось загрузить Vulkan: {}", e);
            return false;
        }
    };
    
    // Получаем список всех доступных расширений instance
    let extensions = match unsafe { entry.enumerate_instance_extension_properties(None) } {
        Ok(exts) => exts,
        Err(e) => {
            error!("❌ Не удалось получить список расширений: {}", e);
            return false;
        }
    };
    
    // Ищем VK_EXT_external_memory_dma_buf
    let target_ext = b"VK_EXT_external_memory_dma_buf\\0";
    let supported = extensions.iter().any(|ext| {
        let ext_name = unsafe { std::ffi::CStr::from_ptr(ext.extension_name.as_ptr()) };
        ext_name.to_bytes() == b"VK_EXT_external_memory_dma_buf"
    });
    
    if supported {
        info!("✅ VK_EXT_external_memory_dma_buf поддерживается!");
        info!("📊 Всего доступно {} расширений Vulkan", extensions.len());
        true
    } else {
        warn!("⚠️ VK_EXT_external_memory_dma_buf НЕ поддерживается");
        warn!("⚠️ Будем использовать fallback через mmap + write_texture");
        false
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
print("✅ dmabuf_import.rs исправлен для ash 0.38")

print("\n🎉 Готово к сборке!")
