//! # Toolbar System
//!
//! Кастомизируемые панели инструментов для окон ZephyrWM.

pub mod item;
pub mod action;

pub use item::{Toolbar, ToolbarItem, ToolbarPosition, ToolbarAlignment};
pub use action::Action;
