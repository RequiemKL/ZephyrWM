/// 3D-трансформация сущности (окна, объекта или камеры) в пространстве ZephyrWM.
/// 
/// В отличие от классического ООП, в ECS (Entity Component System) этот тип данных
/// автоматически становится компонентом, так как реализует `Clone`, `Debug` и является
/// потокобезопасным (`Send + Sync + 'static`).
#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct Transform {
    /// Позиция в 3D-пространстве [X, Y, Z]
    pub position: [f32; 3],
    /// Вращение в радианах [Pitch, Yaw, Roll]
    pub rotation: [f32; 3],
    /// Масштаб по осям [X, Y, Z]
    pub scale: [f32; 3],
}

impl Transform {
    /// Создает новую трансформацию с заданными координатами.
    /// Вращение и масштаб инициализируются значениями по умолчанию.
    pub fn new(x: f32, y: f32, z: f32) -> Self {
        Self {
            position: [x, y, z],
            rotation: [0.0, 0.0, 0.0],
            scale: [1.0, 1.0, 1.0],
        }
    }
    
    /// Создает трансформацию в начале координат (0, 0, 0) с единичным масштабом.
    pub fn at_origin() -> Self {
        Self::new(0.0, 0.0, 0.0)
    }
}

impl Default for Transform {
    fn default() -> Self {
        Self::at_origin()
    }
}
