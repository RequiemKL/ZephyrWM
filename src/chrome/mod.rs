//! # Window Chrome Module
//!
//! Визуальная оболочка окна: рамка, glow, анимации.

pub mod border;
pub mod glow;

pub use border::{WindowBorder, BorderConfig};
pub use glow::{GlowEffect, GlowConfig};
