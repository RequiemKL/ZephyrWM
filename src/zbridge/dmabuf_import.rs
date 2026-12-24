//! # Прямой импорт DMA-BUF через Vulkan
//!
//! Использует VK_EXT_external_memory_dma_buf для нулевого копирования.

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use std::ffi::CStr;
use std::sync::Mutex;
use log::{info, error, warn};
use ash::vk;

/// Глобальный импортер (singleton)
static IMPORTER: Mutex<Option<DmaBufImporter>> = Mutex::new(None);

/// Vulkan импортер DMA-BUF
pub struct DmaBufImporter {
    pub entry: ash::Entry,
    pub instance: ash::Instance,
    pub physical_device: vk::PhysicalDevice,
    pub device: ash::Device,
    pub queue: vk::Queue,
    pub queue_family_index: u32,
}

impl DmaBufImporter {
    pub fn new() -> Result<Self, String> {
        info!("🏗️ Создаем DmaBufImporter...");
        
        let entry = unsafe { ash::Entry::load() }
            .map_err(|e| format!("Не удалось загрузить Vulkan: {}", e))?;
        
        let app_name = c"ZephyrWM";
        let engine_name = c"ZephyrEngine";
        
        let app_info = vk::ApplicationInfo::default()
            .application_name(app_name)
            .application_version(vk::make_api_version(0, 1, 0, 0))
            .engine_name(engine_name)
            .engine_version(vk::make_api_version(0, 1, 0, 0))
            .api_version(vk::API_VERSION_1_2);
        
        let instance_create_info = vk::InstanceCreateInfo::default()
            .application_info(&app_info);
        
        let instance = unsafe { entry.create_instance(&instance_create_info, None) }
            .map_err(|e| format!("Не удалось создать instance: {}", e))?;
        
        let physical_devices = unsafe { instance.enumerate_physical_devices() }
            .map_err(|e| format!("Не удалось получить GPU: {}", e))?;
        
        let mut chosen_device = None;
        let mut chosen_queue_family = 0;
        
        for &pd in &physical_devices {
            let extensions = unsafe { instance.enumerate_device_extension_properties(pd) }
                .unwrap_or_default();
            
            let has_dma_buf = extensions.iter().any(|ext| {
                let ext_name = unsafe { CStr::from_ptr(ext.extension_name.as_ptr()) };
                ext_name.to_bytes() == b"VK_EXT_external_memory_dma_buf"
            });
            
            let has_external_fd = extensions.iter().any(|ext| {
                let ext_name = unsafe { CStr::from_ptr(ext.extension_name.as_ptr()) };
                ext_name.to_bytes() == b"VK_KHR_external_memory_fd"
            });
            
            if !has_dma_buf || !has_external_fd {
                continue;
            }
            
            let queue_props = unsafe { instance.get_physical_device_queue_family_properties(pd) };
            for (idx, family) in queue_props.iter().enumerate() {
                if family.queue_flags.contains(vk::QueueFlags::GRAPHICS) 
                    && family.queue_flags.contains(vk::QueueFlags::COMPUTE) {
                    chosen_device = Some(pd);
                    chosen_queue_family = idx as u32;
                    info!("✅ Выбран GPU с поддержкой DMA-BUF (queue family {})", idx);
                    break;
                }
            }
            
            if chosen_device.is_some() {
                break;
            }
        }
        
        let physical_device = chosen_device
            .ok_or_else(|| "Не найден GPU с поддержкой DMA-BUF".to_string())?;
        
        let device_extensions_raw = [
            ash::khr::external_memory_fd::NAME.as_ptr(),
            ash::ext::external_memory_dma_buf::NAME.as_ptr(),
        ];
        
        let priority = [1.0f32];
        let queue_create_info = vk::DeviceQueueCreateInfo::default()
            .queue_family_index(chosen_queue_family)
            .queue_priorities(&priority);
        
        let device_create_info = vk::DeviceCreateInfo::default()
            .queue_create_infos(std::slice::from_ref(&queue_create_info))
            .enabled_extension_names(&device_extensions_raw);
        
        let device = unsafe { instance.create_device(physical_device, &device_create_info, None) }
            .map_err(|e| format!("Не удалось создать device: {}", e))?;
        
        let queue = unsafe { device.get_device_queue(chosen_queue_family, 0) };
        
        info!("✅ DmaBufImporter создан успешно");
        
        Ok(Self {
            entry,
            instance,
            physical_device,
            device,
            queue,
            queue_family_index: chosen_queue_family,
        })
    }
    
    pub unsafe fn import(&self, fd: RawFd, width: u32, height: u32) -> Result<ImportedDmaBuf, String> {
        info!("🚀 Импортируем DMA-BUF fd={} ({}x{})...", fd, width, height);
        
        let image_create_info = vk::ImageCreateInfo::default()
            .image_type(vk::ImageType::TYPE_2D)
            .format(vk::Format::R8G8B8A8_UNORM)
            .extent(vk::Extent3D { width, height, depth: 1 })
            .mip_levels(1)
            .array_layers(1)
            .samples(vk::SampleCountFlags::TYPE_1)
            .tiling(vk::ImageTiling::OPTIMAL)
            .usage(vk::ImageUsageFlags::SAMPLED | vk::ImageUsageFlags::TRANSFER_DST)
            .sharing_mode(vk::SharingMode::EXCLUSIVE)
            .initial_layout(vk::ImageLayout::UNDEFINED);
        
        let image = self.device.create_image(&image_create_info, None)
            .map_err(|e| format!("Не удалось создать image: {}", e))?;
        
        let mem_requirements = self.device.get_image_memory_requirements(image);
        let mem_properties = self.instance.get_physical_device_memory_properties(self.physical_device);
        
        let mut memory_type_index = None;
        for i in 0..mem_properties.memory_type_count {
            if mem_requirements.memory_type_bits & (1 << i) != 0 {
                memory_type_index = Some(i);
                break;
            }
        }
        
        let memory_type_index = memory_type_index
            .ok_or_else(|| "Не найден подходящий тип памяти".to_string())?;
        
        // Создаем структуры для push_next вручную, чтобы избежать проблем с borrow checker
        let mut import_fd_info = vk::ImportMemoryFdInfoKHR::default()
            .handle_type(vk::ExternalMemoryHandleTypeFlags::DMA_BUF_EXT)
            .fd(fd);
        
        let mut memory_allocate_info = vk::MemoryAllocateInfo::default()
            .allocation_size(mem_requirements.size)
            .memory_type_index(memory_type_index);
        
        // SAFETY: push_next требует, чтобы переданная структура жила дольше, чем memory_allocate_info.
        // Мы передаем ссылку на import_fd_info, который живет в этой же области видимости.
        memory_allocate_info.p_next = &mut import_fd_info as *mut _ as *mut _;
        
        let memory = self.device.allocate_memory(&memory_allocate_info, None)
            .map_err(|e| format!("Не удалось импортировать DMA-BUF: {}", e))?;
        
        self.device.bind_image_memory(image, memory, 0)
            .map_err(|e| format!("Не удалось привязать память: {}", e))?;
        
        info!("✅ DMA-BUF импортирован успешно (image={:?}, memory={:?})", image, memory);
        
        Ok(ImportedDmaBuf {
            width,
            height,
            format: vk::Format::R8G8B8A8_UNORM,
            image,
            memory,
            device: self.device.clone(),
        })
    }
}

impl Drop for DmaBufImporter {
    fn drop(&mut self) {
        info!("🗑️ Освобождаем DmaBufImporter");
        unsafe {
            self.device.destroy_device(None);
            self.instance.destroy_instance(None);
        }
    }
}

pub struct ImportedDmaBuf {
    pub width: u32,
    pub height: u32,
    pub format: vk::Format,
    pub image: vk::Image,
    pub memory: vk::DeviceMemory,
    device: ash::Device,
}

impl Drop for ImportedDmaBuf {
    fn drop(&mut self) {
        info!("🗑️ Освобождаем ImportedDmaBuf (image={:?})", self.image);
        unsafe {
            self.device.destroy_image(self.image, None);
            self.device.free_memory(self.memory, None);
        }
    }
}

pub fn init_importer() -> bool {
    match DmaBufImporter::new() {
        Ok(importer) => {
            let mut guard = IMPORTER.lock().unwrap();
            *guard = Some(importer);
            true
        }
        Err(e) => {
            error!("❌ Не удалось инициализировать DmaBufImporter: {}", e);
            false
        }
    }
}

/// Безопасная обертка для импорта
pub fn import_dmabuf(fd: RawFd, width: u32, height: u32) -> Option<ImportedDmaBuf> {
    let guard = IMPORTER.lock().unwrap();
    match guard.as_ref() {
        Some(importer) => {
            // SAFETY: fd должен быть валидным DMA-BUF, а importer инициализирован
            unsafe {
                match importer.import(fd, width, height) {
                    Ok(buf) => Some(buf),
                    Err(e) => {
                        error!("❌ Ошибка импорта: {}", e);
                        None
                    }
                }
            }
        }
        None => {
            error!("❌ Импортер не инициализирован");
            None
        }
    }
}

pub fn check_dmabuf_support() -> bool {
    info!("🔍 Проверяем поддержку прямого импорта DMA-BUF...");
    
    let entry = match unsafe { ash::Entry::load() } {
        Ok(e) => e,
        Err(_e) => {
            error!("❌ Не удалось загрузить Vulkan");
            return false;
        }
    };
    
    let app_name = c"ZephyrWM";
    let engine_name = c"ZephyrEngine";
    
    let app_info = vk::ApplicationInfo::default()
        .application_name(app_name)
        .application_version(vk::make_api_version(0, 1, 0, 0))
        .engine_name(engine_name)
        .engine_version(vk::make_api_version(0, 1, 0, 0))
        .api_version(vk::API_VERSION_1_2);
    
    let create_info = vk::InstanceCreateInfo::default().application_info(&app_info);
    
    let instance = match unsafe { entry.create_instance(&create_info, None) } {
        Ok(inst) => inst,
        Err(_e) => {
            error!("❌ Не удалось создать instance");
            return false;
        }
    };
    
    let physical_devices = match unsafe { instance.enumerate_physical_devices() } {
        Ok(devices) => devices,
        Err(_e) => {
            unsafe { instance.destroy_instance(None); }
            return false;
        }
    };
    
    let mut supported = false;
    for &pd in &physical_devices {
        let extensions = unsafe { instance.enumerate_device_extension_properties(pd) }
            .unwrap_or_default();
        
        let has_dma_buf = extensions.iter().any(|ext| {
            let name = unsafe { CStr::from_ptr(ext.extension_name.as_ptr()) };
            name.to_bytes() == b"VK_EXT_external_memory_dma_buf"
        });
        
        if has_dma_buf {
            supported = true;
            break;
        }
    }
    
    unsafe { instance.destroy_instance(None); }
    
    if supported {
        info!("✅ Прямой импорт DMA-BUF доступен!");
    } else {
        warn!("⚠️ Прямой импорт DMA-BUF НЕ поддерживается");
    }
    
    supported
}
