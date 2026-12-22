/// Представление 2D-поверхности окна приложения.
/// 
/// В будущем этот компонент будет содержать ссылку на DMA-BUF буфер или `wgpu::Texture`,
/// позволяя композитору рендерить содержимое чужих приложений как текстуры в 3D-сцене.
#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct WindowSurface {
    /// Ширина поверхности в пикселях
    pub width: u32,
    /// Высота поверхности в пикселях
    pub height: u32,
    /// Заголовок окна (для отладки и UI)
    pub title: String,
    /// Флаг фокуса ввода (принимает ли окно события клавиатуры/мыши)
    pub is_focused: bool,
}

impl WindowSurface {
    /// Создает новую поверхность окна с заданными размерами и заголовком.
    pub fn new(width: u32, height: u32, title: &str) -> Self {
        Self {
            width,
            height,
            title: title.to_string(),
            is_focused: false,
        }
    }
}
