//! # DMA-BUF Integration

#![allow(dead_code)]

use std::os::unix::io::RawFd;
use wgpu;

/// Импортирует DMA-BUF fd в wgpu Texture
pub unsafe fn import_dmabuf_as_texture(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    fd: RawFd,
    width: u32,
    height: u32,
    format: wgpu::TextureFormat,
) -> Option<wgpu::Texture> {
    use memmap2::MmapOptions;
    use std::os::unix::io::FromRawFd;
    use std::fs::File;
    
    // SAFETY: fd должен быть валидным DMA-BUF file descriptor
    let file = unsafe { File::from_raw_fd(fd) };
    let size = (width * height * 4) as usize;
    
    // SAFETY: mmap безопасен, если файл корректен и размер верен
    let mmap = match unsafe { MmapOptions::new().len(size).map(&file) } {
        Ok(m) => m,
        Err(e) => {
            log::error!("❌ Не удалось замапить DMA-BUF: {}", e);
            return None;
        }
    };
    
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("DMA-BUF Texture"),
        size: wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    });
    
    queue.write_texture(
        wgpu::ImageCopyTexture {
            texture: &texture,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        &mmap,
        wgpu::ImageDataLayout {
            offset: 0,
            bytes_per_row: Some(width * 4),
            rows_per_image: Some(height),
        },
        wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
    );
    
    Some(texture)
}
