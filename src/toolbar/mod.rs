//! # Toolbar System
//!
//! Кастомизируемые панели инструментов для окон ZephyrWM.

pub mod item;
pub mod action;

#[allow(unused_imports)]
pub use item::{Toolbar, ToolbarItem, ToolbarPosition, ToolbarAlignment};
#[allow(unused_imports)]
pub use action::Action;
