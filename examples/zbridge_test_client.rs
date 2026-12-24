use std::os::unix::net::UnixStream;
use std::io::Write;

fn main() {
    println!("🧪 Запуск тестового клиента Z-Bridge с DMA-BUF...");
    
    // Подключение к серверу
    let mut stream = None;
    for attempt in 1..=5 {
        match UnixStream::connect("./zephyrwm.sock") {
            Ok(s) => { stream = Some(s); break; }
            Err(e) => {
                eprintln!("⏳ Попытка {}: {}", attempt, e);
                std::thread::sleep(std::time::Duration::from_secs(1));
            }
        }
    }
    
    let stream = match stream {
        Some(s) => s,
        None => { eprintln!("❌ Не удалось подключиться"); return; }
    };
    println!("✅ Подключено к серверу");
    
    // Параметры буфера
    let width = 800u32;
    let height = 600u32;
    let size = (width * height * 4) as usize; // RGBA8
    
    println!("📦 Создаем shared memory (memfd) размером {} байт...", size);
    
    // Создаем memfd (anonymous shared memory)
    let memfd = unsafe {
        libc::memfd_create(b"zephyr-test-buffer\0".as_ptr() as *const i8, 0)
    };
    
    if memfd < 0 {
        eprintln!("❌ Не удалось создать memfd");
        return;
    }
    println!("✅ memfd создан: fd={}", memfd);
    
    // Устанавливаем размер
    if unsafe { libc::ftruncate(memfd, size as libc::off_t) } < 0 {
        eprintln!("❌ Не удалось установить размер memfd");
        unsafe { libc::close(memfd); }
        return;
    }
    
    // Маппим в память для записи
    let mmap = unsafe {
        libc::mmap(
            std::ptr::null_mut(),
            size,
            libc::PROT_READ | libc::PROT_WRITE,
            libc::MAP_SHARED,
            memfd,
            0,
        )
    };
    
    if mmap == libc::MAP_FAILED {
        eprintln!("❌ Не удалось замапить memfd");
        unsafe { libc::close(memfd); }
        return;
    }
    
    // Заполняем буфер градиентом (RGBA)
    println!("🎨 Заполняем буфер градиентом...");
    let pixels = unsafe { std::slice::from_raw_parts_mut(mmap as *mut u8, size) };
    
    for y in 0..height {
        for x in 0..width {
            let idx = ((y * width + x) * 4) as usize;
            pixels[idx] = (x as f32 / width as f32 * 255.0) as u8;     // R
            pixels[idx + 1] = (y as f32 / height as f32 * 255.0) as u8; // G
            pixels[idx + 2] = 128;                                       // B
            pixels[idx + 3] = 255;                                       // A
        }
    }
    
    // Отправляем сообщение Buffer с fd
    let msg = zephyrwm::zbridge::protocol::ZMessage::new_buffer(
        width as u16,
        height as u16,
        memfd,
    );
    
    println!("📤 Отправляем Buffer сообщение с dma_fd={}...", memfd);
    match zephyrwm::zbridge::protocol::send_message_with_fd(&stream, &msg) {
        Ok(_) => println!("✅ Buffer отправлен"),
        Err(e) => eprintln!("❌ Ошибка отправки: {}", e),
    }
    
    // Ждем подтверждения от сервера (опционально)
    std::thread::sleep(std::time::Duration::from_secs(2));
    
    // Очищаем
    unsafe {
        libc::munmap(mmap, size);
        libc::close(memfd);
    }
    
    println!("🎉 Тест DMA-BUF завершен");
}
