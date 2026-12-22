/// Представление 2D-поверхности окна (будущий DMA-BUF буфер)
#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct WindowSurface {
    pub width: u32,
    pub height: u32,
    pub title: String,
    pub is_focused: bool,
}

impl WindowSurface {
    pub fn new(width: u32, height: u32, title: &str) -> Self {
        Self {
            width,
            height,
            title: title.to_string(),
            is_focused: false,
        }
    }
}
