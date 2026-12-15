# hyprland-dotfiles

Configuración personal y gestor de temas para **Hyprland** en **Arch Linux**, con motor en Python (`config/hypr/themes/selector.py`), interfaz en PyQt6 (`config/hypr/themes/theme_gui_qt.py`) y script de instalación (`config/hypr/install.sh`). Proyecto desarrollado mediante **vibecoding** con auditoría y revisión manual.

## Instalación

```bash
git clone https://github.com/Jesurexd/hyprland-dotfiles.git ~/dotfiles
bash ~/dotfiles/config/hypr/install.sh
```

## Qué gestiona
- Componentes de tema: `wallpaper`, `foot`, `waybar`, `wofi`, `hyprland`, `mako`.
- Motor CLI: `config/hypr/themes/selector.py` (crea enlaces simbólicos dinámicos usando el `$HOME` del usuario actual).
- Interfaz gráfica: `config/hypr/themes/theme_gui_qt.py` (PyQt6, paleta dinámica por tema, vista previa con respaldo a `fondo.*` y visor ampliado al hacer clic).

## Dependencias usadas (Arch Linux)
- `python` (`python3`) y `python-pyqt6`
- `foot`
- `awww`
- `waybar`
- `wofi`
- `mako`
- `hyprland` (`hyprctl`)
- `xdg-utils` (`xdg-open`)

## Qué pide `install.sh` al ejecutarse
1. Si faltan dependencias, pregunta si deseas instalar solo las faltantes con `pacman -S --needed`.
2. Crea un respaldo automático previo en `~/.config/hypr_backup_<fecha>_<hora>` si existe `~/.config/hypr`.
3. Pregunta si deseas **integrar** `hyprland.lua` o **conservar** la configuración de Hyprland de la PC (dejando `hyprland.lua.example` como referencia).

## Atajo y uso
- Atajo principal: `Mod + T` lanza `config/hypr/themes/theme_gui_qt.py`.
- Si no tienes el atajo bindeado o conservas tu propia configuración de Hyprland sin copiar `hyprland.lua`, ejecuta `python3 ~/.config/hypr/themes/theme_gui_qt.py` directamente o agrega el bind manualmente.

## Demostraciones / Previews de los temas actuales
- **cleanwhite:**
  ![cleanwhite](config/hypr/themes/cleanwhite/preview.png)
- **cyberpunk:**
  ![cyberpunk](config/hypr/themes/cyberpunk/preview.png)
- **mc_us:**
  ![mc_us](config/hypr/themes/mc_us/preview.png)
- **pixel:**
  ![pixel](config/hypr/themes/pixel/preview.png)

## Pendiente para futuras iteraciones
- Integraciones opcionales adicionales (por ejemplo, Kitty u Oh My Shell), detección personalizada de herramientas preferidas del usuario y evaluación de configuraciones de exploradores de archivos (Thunar o Dolphin).
