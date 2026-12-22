# 🌬️ ZephyrWM

> *A next-generation, spatial 3D window manager and compositor.*

ZephyrWM стирает границу между рабочим столом и игровым движком. Это не просто замена X11 или Wayland — это **пространственная операционная система**, где окна живут в 3D-мире, подчиняются физике, имеют произвольные формы и могут взаимодействовать друг с другом.

Написан на **Rust** для максимальной производительности, безопасности и параллелизма.

## ✨ Ключевые особенности (Vision)

- 🌌 **Мульти-сцены (Multi-Scene)**: Мгновенное переключение между рабочими пространствами с разными 3D-окружениями (от "рабочего чулана" до "Лунной базы") с кинематографичными переходами.
- 🚪 **Портальные двери**: Открой дверь в своей комнате и войди в реальную 3D-сцену друга через P2P-соединение (WebRTC).
- 🎨 **Непрямоугольные окна**: Окна могут быть любой формы (круги, звезды, кастомные glTF-меши) с динамическими шейдерными искажениями.
- 🎵 **Интерактивные 3D-приложения**: Перетаскивай MP3-файлы прямо на 3D-модель винилового проигрывателя или магнитолы. Меняй темы приложений через `.xtheme` пакеты.
- 🐾 **AI Питомцы**: Живые существа (коты, драконы, кастомные персонажи), которые бродят по твоей сцене, реагируют на уведомления и музыку с помощью Behavior Trees.
- 🕶️ **Immersive Mode**: Нет VR-очков? Не проблема. Режим иммерсивного рабочего стола с отслеживанием рук и лица через обычную веб-камеру (MediaPipe) и параллакс-эффектом.
- 🏓 **Physics Mode**: Включи гравитацию и играй в пинг-понг, отбивая мяч окнами браузера и терминала.

## 🏗️ Архитектура

- **Ядро**: Rust (безопасность памяти, нулевая стоимость абстракций).
- **Рендеринг**: `wgpu` (Vulkan/Metal/DX12) для композитинга 2D-поверхностей и 3D-сцен.
- **Управление состоянием**: ECS (Entity Component System) для молниеносной синхронизации и легкой интеграции мультиплеера.
- **Сеть**: WebRTC (P2P) для синхронизации сцен, стриминга окон и drag-n-drop файлов между пользователями.
- **Совместимость**: Мост (Bridge) для запуска существующих X11 и Wayland приложений как 2D-текстур в 3D-пространстве.

## 🗺️ Дорожная карта (Roadmap)

- [ ] **Фаза 1**: Локальный MVP (Ядро Rust, ECS, базовый рендер 2D-окон в 3D, сферическая раскладка).
- [ ] **Фаза 2**: Продвинутая локальная версия (Physics mode, Game mode, нодовая логика, мост X11/Wayland).
- [ ] **Фаза 3**: Мультиплеер (WebRTC P2P, синхронизация ECS, стриминг групп окон).
- [ ] **Фаза 4**: Порталы и Темы (Двери в комнаты друзей, система `.ztheme` для приложений).
- [ ] **Фаза 5**: Мульти-сцены (Менеджер сцен, анимации переходов, сохранение состояния).
- [ ] **Фаза 6**: AR/VR и Webcam Mode (OpenXR, MediaPipe трекинг, параллакс).
- [ ] **Фаза 7**: AI Pets и Экосистема (Behavior trees, маркетплейс `.zscene` / `.zpet`).

## 🚀 Начало работы

> *Проект находится на ранней стадии активной разработки. Присоединяйтесь к созданию будущего!*

# Скоро здесь будут инструкции по сборке из исходников
  git clone https://github.com/requiemkl/zephyrwm.git
  cd zephyrwm
  cargo build --release

🤝 Участие в разработке
Мы ищем энтузиастов в области:

    Rust / wgpu / bevy или hecs (ECS)
    Графических шейдеров (WGSL)
    Сетевых технологий (WebRTC, P2P)
    3D-дизайна и создания тем/моделей

## 🐛 Known Upstream Warnings

When running ZephyrWM, you may see some warnings in the terminal that are **not** caused by our code, but are known issues in upstream libraries:

- `Unrecognized present mode 1000361000` — This is a known issue in `wgpu` when working with NVIDIA drivers. The present mode is an NVIDIA-specific extension that `wgpu` doesn't recognize yet. It does not affect functionality.
- Other Vulkan/GLES-related warnings may appear depending on your system configuration.

We are actively monitoring these issues and will update dependencies as fixes become available.

## 🔧 Development Setup

For development, we recommend installing Vulkan validation layers:
```bash
# Arch Linux
sudo pacman -S vulkan-validation-layers

# Ubuntu/Debian
sudo apt install vulkan-validationlayers
'''
This enables Vulkan's built-in error checking, which catches many GPU programming mistakes early.

📜 Лицензия
Этот проект распространяется под лицензией MIT

## 🐛 Known Upstream Warnings

When running ZephyrWM, you may see some warnings in the terminal that are **not** caused by our code, but are known issues in upstream libraries:

- `Unrecognized present mode 1000361000` — This is a known issue in `wgpu` when working with NVIDIA drivers. The present mode is an NVIDIA-specific extension that `wgpu` doesn't recognize yet. It does not affect functionality.
- Other Vulkan/GLES-related warnings may appear depending on your system configuration.

We are actively monitoring these issues and will update dependencies as fixes become available.

## 🔧 Development Setup

For development, we recommend installing Vulkan validation layers:
```bash
# Arch Linux
sudo pacman -S vulkan-validation-layers

# Ubuntu/Debian
sudo apt install vulkan-validationlayers
This enables Vulkan's built-in error checking, which catches many GPU programming mistakes early.
