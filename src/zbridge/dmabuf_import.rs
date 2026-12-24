//! # Прямой импорт DMA-BUF через Vulkan
//!
//! Использует VK_EXT_external_memory_dma_buf для нулевого копирования.
//! ВАЖНО: использует ТОТ ЖЕ device, что и Renderer (для vkCmdCopyImage).

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use std::ffi::CStr;
use log::{info, error, warn};
use ash::vk;

/// Импортер DMA-BUF (не владеет device, использует из Renderer)
pub struct DmaBufImporter {
    instance: ash::Instance,
    physical_device: vk::PhysicalDevice,
    pub device: ash::Device, // Клон device из Renderer
}

impl DmaBufImporter {
    /// Создает импортер, используя device из Renderer
    pub fn new_with_device(
        instance: &ash::Instance,
        physical_device: vk::PhysicalDevice,
        device: &ash::Device,
    ) -> Self {
        info!("🏗️ Создаем DmaBufImporter с device из Renderer...");
        
        Self {
            instance: instance.clone(),
            physical_device,
            device: device.clone(),
        }
    }
    
    /// Импортирует DMA-BUF fd в VkImage на device Renderer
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
        
        let image = unsafe { self.device.create_image(&image_create_info, None) }
            .map_err(|e| format!("Не удалось создать image: {}", e))?;
        
        let mem_requirements = unsafe { self.device.get_image_memory_requirements(image) };
        let mem_properties = unsafe { self.instance.get_physical_device_memory_properties(self.physical_device) };
        
        let mut memory_type_index = None;
        for i in 0..mem_properties.memory_type_count {
            if mem_requirements.memory_type_bits & (1 << i) != 0 {
                memory_type_index = Some(i);
                break;
            }
        }
        
        let memory_type_index = memory_type_index
            .ok_or_else(|| "Не найден подходящий тип памяти".to_string())?;
        
        let mut import_fd_info = vk::ImportMemoryFdInfoKHR::default()
            .handle_type(vk::ExternalMemoryHandleTypeFlags::DMA_BUF_EXT)
            .fd(fd);
        
        let mut memory_allocate_info = vk::MemoryAllocateInfo::default()
            .allocation_size(mem_requirements.size)
            .memory_type_index(memory_type_index);
        
        memory_allocate_info.p_next = &mut import_fd_info as *mut _ as *mut _;
        
        let memory = unsafe { self.device.allocate_memory(&memory_allocate_info, None) }
            .map_err(|e| format!("Не удалось импортировать DMA-BUF: {}", e))?;
        
        unsafe { self.device.bind_image_memory(image, memory, 0) }
            .map_err(|e| format!("Не удалось привязать память: {}", e))?;
        
        info!("✅ DMA-BUF импортирован на device Renderer (image={:?})", image);
        
        Ok(ImportedDmaBuf {
            fd,
            width,
            height,
            format: vk::Format::R8G8B8A8_UNORM,
            image,
            memory,
            device: self.device.clone(),
        })
    }
}

pub struct ImportedDmaBuf {
    pub fd: RawFd,
    pub width: u32,
    pub height: u32,
    pub format: vk::Format,
    pub image: vk::Image,
    pub memory: vk::DeviceMemory,
    pub device: ash::Device,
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

/// Проверяет поддержку DMA-BUF (для логирования при старте)
pub fn check_dmabuf_support() -> bool {
    info!("🔍 Проверяем поддержку прямого импорта DMA-BUF...");
    
    let entry = match unsafe { ash::Entry::load() } {
        Ok(e) => e,
        Err(_) => return false,
    };
    
    let app_info = vk::ApplicationInfo::default()
        .application_name(c"ZephyrWM")
        .api_version(vk::API_VERSION_1_2);
    
    let create_info = vk::InstanceCreateInfo::default().application_info(&app_info);
    
    let instance = match unsafe { entry.create_instance(&create_info, None) } {
        Ok(inst) => inst,
        Err(_) => return false,
    };
    
    let physical_devices = match unsafe { instance.enumerate_physical_devices() } {
        Ok(devices) => devices,
        Err(_) => {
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
