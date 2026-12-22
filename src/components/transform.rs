/// 3D-трансформация сущности (окна, объекта, камеры)
#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct Transform {
    pub position: [f32; 3], // X, Y, Z
    pub rotation: [f32; 3], // Pitch, Yaw, Roll (в радианах)
    pub scale: [f32; 3],    // Масштаб по осям
}

impl Transform {
    pub fn new(x: f32, y: f32, z: f32) -> Self {
        Self {
            position: [x, y, z],
            rotation: [0.0, 0.0, 0.0],
            scale: [1.0, 1.0, 1.0],
        }
    }
    
    pub fn at_origin() -> Self {
        Self::new(0.0, 0.0, 0.0)
    }
}

impl Default for Transform {
    fn default() -> Self {
        Self::at_origin()
    }
}
