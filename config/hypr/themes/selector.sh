#!/bin/bash
THEMES_DIR="$HOME/.config/hypr/themes"
ACTIVE_DIR="$THEMES_DIR/active"

# Obtener lista de carpetas excluyendo 'active'
LISTA_TEMAS=$(ls -d "$THEMES_DIR"/*/ 2>/dev/null | xargs -n 1 basename | grep -v "^active$")

if [ -z "$LISTA_TEMAS" ]; then
    notify-send -u critical "Error" "No se encontraron carpetas de temas."
    exit 1
fi

# Calcular cantidad de opciones para que Wofi se ajuste exacto
NUM_LINES=$(echo "$LISTA_TEMAS" | wc -l)

# Menú Wofi adaptativo
TEMA=$(echo "$LISTA_TEMAS" | wofi --dmenu --prompt "Selecciona tema global:" --lines "$NUM_LINES" --width 300)

if [ -n "$TEMA" ]; then
    TARGET_DIR="$THEMES_DIR/$TEMA"

    # Validar que los archivos esenciales existan
    if [ ! -s "$TARGET_DIR/hyprland_theme.lua" ] || \
       [ ! -s "$TARGET_DIR/waybar_style.css" ] || \
       [ ! -s "$TARGET_DIR/waybar_config.jsonc" ] || \
       [ ! -s "$TARGET_DIR/wofi_style.css" ]; then
        notify-send -u critical "Tema incompleto" "A la carpeta '$TEMA' le faltan archivos de configuración."
        exit 1
    fi

    # 1. Enlazar archivos principales a la carpeta active/
    ln -sf "$TARGET_DIR/hyprland_theme.lua" "$ACTIVE_DIR/hyprland_theme.lua"
    ln -sf "$TARGET_DIR/waybar_style.css" "$ACTIVE_DIR/waybar_style.css"
    ln -sf "$TARGET_DIR/waybar_config.jsonc" "$ACTIVE_DIR/waybar_config.jsonc"
    ln -sf "$TARGET_DIR/wofi_style.css" "$ACTIVE_DIR/wofi_style.css"
    ln -sf "$TARGET_DIR/theme.conf" "$ACTIVE_DIR/theme.conf"

    # 2. Enlazar a las rutas oficiales del sistema (Hyprland, Waybar, Wofi y Kitty)
    ln -sf "$ACTIVE_DIR/waybar_style.css" ~/.config/waybar/style.css
    ln -sf "$ACTIVE_DIR/waybar_config.jsonc" ~/.config/waybar/config.jsonc
    ln -sf "$ACTIVE_DIR/wofi_style.css" ~/.config/wofi/style.css
    ln -sf "$ACTIVE_DIR/theme.conf" ~/.config/kitty/current-theme.conf

    # 3. Detectar y aplicar automáticamente el fondo de pantalla propio del tema
    WALLPAPER=""
    for ext in png jpg jpeg webp; do
        if [ -f "$TARGET_DIR/fondo.$ext" ]; then
            WALLPAPER="$TARGET_DIR/fondo.$ext"
            break
        elif [ -f "$TARGET_DIR/background.$ext" ]; then
            WALLPAPER="$TARGET_DIR/background.$ext"
            break
        fi
    done

    if [ -n "$WALLPAPER" ]; then
        # Verificar si awww-daemon ya responde, si no, levantarlo limpiamente
        if ! awww query &>/dev/null; then
            pkill -x awww-daemon 2>/dev/null || true
            rm -f /run/user/$(id -u)/wayland-*-awww-daemon.sock 2>/dev/null || true
            awww-daemon &>/dev/null &
            sleep 0.3
        fi
        awww img "$WALLPAPER" --transition-type grow --transition-duration 2
    fi

    # 4. Aplicar configuraciones de Mako específicas según el tema seleccionado
    if [ "$TEMA" == "mc_us" ]; then
        cat << 'EOF' > ~/.config/mako/config
font=JetBrainsMono Nerd Font 10
background-color=#04202eaa
text-color=#e1f2fa
border-color=#4fb3da
border-size=2
border-radius=8
default-timeout=5000
EOF

    elif [ "$TEMA" == "pixel" ]; then
        cat << 'EOF' > ~/.config/mako/config
font=JetBrainsMono Nerd Font 10
background-color=#0b2a2aaa
text-color=#b7e7ce
border-color=#2e9e7e
border-size=2
border-radius=8
default-timeout=5000
EOF

    elif [ "$TEMA" == "cyberpunk" ]; then
        cat << 'EOF' > ~/.config/mako/config
font=JetBrainsMono Nerd Font 10
background-color=#121218aa
text-color=#e0e0e0
border-color=#9370db
border-size=2
border-radius=8
default-timeout=5000
EOF

    elif [ "$TEMA" == "cleanwhite" ]; then
        cat << 'EOF' > ~/.config/mako/config
font=JetBrainsMono Nerd Font 10
background-color=#f0f0f5ee
text-color=#2e2e38
border-color=#4a4a5a
border-size=2
border-radius=10
default-timeout=5000
EOF
    fi

    # 5. Recarga robusta y sincronizada de componentes del sistema
    hyprctl reload &>/dev/null

    # Reiniciar Waybar limpio
    pkill waybar
    nohup waybar >/dev/null 2>&1 &

    # Reiniciar Mako limpio con un respiro de 0.2s
    pkill mako
    sleep 0.2
    nohup mako >/dev/null 2>&1 &

    # Forzar a Kitty a recargar su tema actual en vivo si está abierta
    if command -v kitty &> /dev/null; then
        kitty +kitten themes --reload-in=all Default 2>/dev/null || true
    fi

    notify-send "Tema Global Aplicado" "Sincronizado con éxito: $TEMA"
fi