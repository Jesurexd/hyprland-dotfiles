# Gestor de Temas para Hyprland (`selector.py` + `theme_gui_qt.py`)

## Qué gestiona
- Componentes de tema: `wallpaper`, `foot`, `waybar`, `wofi`, `hyprland`, `mako`.
- Motor CLI: `themes/selector.py` (crea enlaces simbólicos dinámicos usando el `$HOME` del usuario actual).
- Interfaz gráfica: `themes/theme_gui_qt.py` (PyQt6, paleta dinámica por tema, vista previa con respaldo a `fondo.*` y visor ampliado al hacer clic).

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

## Pendiente para futuras iteraciones
- Integraciones opcionales adicionales (por ejemplo, Kitty u Oh My Shell) y detección personalizada de herramientas preferidas del usuario.

## Atajo y estado estable
- Atajo principal: `Mod + T` lanza `themes/theme_gui_qt.py`.
- Fondo de `mc_us`: `fondo.png` (3840x2160) verificado sin chunks `tEXt`/`zTXt`/`iTXt`/`eXIf`.
- Próximas integraciones futuras: evaluar configuración de explorador de archivos (Thunar o Dolphin) y opciones extra.
