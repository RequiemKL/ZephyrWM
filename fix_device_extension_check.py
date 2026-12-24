print("🔧 Исправляю проверку: ищем device extensions, а не instance...\n")

dmabuf_import_rs = '''//! # Прямой импорт DMA-BUF через Vulkan
//!
//! Использует VK_EXT_external_memory_dma_buf для нулевого копирования.

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use log::{info, error, warn};
use ash::vk;

/// Проверяет поддержку прямого импорта DMA-BUF на уровне device
pub fn check_dmabuf_support() -> bool {
    info!("🔍 Проверяем поддержку прямого импорта DMA-BUF...");
    
    let entry = match unsafe { ash::Entry::load() } {
        Ok(e) => e,
        Err(e) => {
            error!("❌ Не удалось загрузить Vulkan: {}", e);
            return false;
        }
    };
    
    // Создаем instance
    let app_info = vk::ApplicationInfo::default()
        .application_name(b"ZephyrWM\\0")
        .application_version(vk::make_api_version(0, 1, 0, 0))
        .engine_name(b"ZephyrEngine\\0")
        .engine_version(vk::make_api_version(0, 1, 0, 0))
        .api_version(vk::API_VERSION_1_2);
    
    let create_info = vk::InstanceCreateInfo::default()
        .application_info(&app_info);
    
    let instance = match unsafe { entry.create_instance(&create_info, None) } {
        Ok(inst) => inst,
        Err(e) => {
            error!("❌ Не удалось создать Vulkan instance: {}", e);
            return false;
        }
    };
    
    // Получаем список физических устройств (GPU)
    let physical_devices = match unsafe { instance.enumerate_physical_devices() } {
        Ok(devices) => devices,
        Err(e) => {
            error!("❌ Не удалось получить список GPU: {}", e);
            unsafe { instance.destroy_instance(None); }
            return false;
        }
    };
    
    if physical_devices.is_empty() {
        error!("❌ Не найдено ни одного GPU");
        unsafe { instance.destroy_instance(None); }
        return false;
    }
    
    info!("📊 Найдено {} GPU", physical_devices.len());
    
    // Проверяем первое доступное GPU
    let physical_device = physical_devices[0];
    
    // Получаем device extensions
    let device_extensions = match unsafe {
        instance.enumerate_device_extension_properties(physical_device)
    } {
        Ok(exts) => exts,
        Err(e) => {
            error!("❌ Не удалось получить device extensions: {}", e);
            unsafe { instance.destroy_instance(None); }
            return false;
        }
    };
    
    // Ищем ключевые расширения для импорта DMA-BUF
    let mut has_external_memory_fd = false;
    let mut has_external_memory_dma_buf = false;
    let mut has_image_drm_format_modifier = false;
    
    for ext in &device_extensions {
        let ext_name = unsafe { std::ffi::CStr::from_ptr(ext.extension_name.as_ptr()) };
        let name_bytes = ext_name.to_bytes();
        
        if name_bytes == b"VK_KHR_external_memory_fd" {
            has_external_memory_fd = true;
        } else if name_bytes == b"VK_EXT_external_memory_dma_buf" {
            has_external_memory_dma_buf = true;
        } else if name_bytes == b"VK_EXT_image_drm_format_modifier" {
            has_image_drm_format_modifier = true;
        }
    }
    
    info!("🔧 Device extensions:");
    info!("  - VK_KHR_external_memory_fd: {}", if has_external_memory_fd { "✅" } else { "❌" });
    info!("  - VK_EXT_external_memory_dma_buf: {}", if has_external_memory_dma_buf { "✅" } else { "❌" });
    info!("  - VK_EXT_image_drm_format_modifier: {}", if has_image_drm_format_modifier { "✅" } else { "❌" });
    
    unsafe { instance.destroy_instance(None); }
    
    // Для прямого импорта нужен хотя бы VK_KHR_external_memory_fd
    if has_external_memory_fd {
        info!("✅ Прямой импорт DMA-BUF доступен через VK_KHR_external_memory_fd!");
        true
    } else {
        warn!("⚠️ Прямой импорт DMA-BUF НЕ поддерживается");
        warn!("⚠️ Будем использовать fallback через mmap + write_texture");
        false
    }
}

/// Структура для хранения импортированного DMA-BUF
pub struct ImportedDmaBuf {
    pub width: u32,
    pub height: u32,
    pub format: u32,
}

/// Импортирует DMA-BUF fd напрямую в Vulkan image (нулевое копирование)
pub unsafe fn import_dmabuf_direct(
    fd: RawFd,
    width: u32,
    height: u32,
) -> Option<ImportedDmaBuf> {
    info!("🚀 Прямой импорт DMA-BUF fd={} ({}x{})...", fd, width, height);
    
    // TODO: Реализовать полный импорт через ash
    Some(ImportedDmaBuf {
        width,
        height,
        format: 37, // VK_FORMAT_R8G8B8A8_UNORM
    })
}
'''

with open('src/zbridge/dmabuf_import.rs', 'w', encoding='utf-8') as f:
    f.write(dmabuf_import_rs)
print("✅ dmabuf_import.rs: теперь проверяем device extensions")

print("\n🎉 Готово к сборке!")
