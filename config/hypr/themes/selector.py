#!/usr/bin/env python3
import os
import shutil
import subprocess
import time
from pathlib import Path

# Definición de rutas base usando pathlib
HOME = Path.home()
THEMES_DIR = HOME / ".config" / "hypr" / "themes"
ACTIVE_DIR = THEMES_DIR / "active"

def notify(title, message, urgency="normal"):
    """Envía notificaciones de escritorio usando notify-send."""
    subprocess.run(["notify-send", "-u", urgency, title, message])

def sincronizar_foot_con_wal(target_foot_path):
    """Genera un foot.ini perfecto leyendo directamente la paleta cruda de Pywal."""
    wal_colors_file = HOME / ".cache" / "wal" / "colors"
    if not wal_colors_file.exists():
        return

    lines = wal_colors_file.read_text().splitlines()
    if len(lines) < 16:
        return

    # Extraer los códigos hexadecimales limpios de Pywal
    c = [line.strip("#") for line in lines[:16]]

    foot_content = f"""[main]
font=JetBrainsMono Nerd Font:size=10
pad=12x12
initial-window-size-chars=110x30

[scrollback]
lines=10000

[cursor]
style=beam
blink=yes

[colors-dark]
alpha=0.85
background={c[0]}
foreground={c[7]}

regular0={c[0]}
regular1={c[1]}
regular2={c[2]}
regular3={c[3]}
regular4={c[4]}
regular5={c[5]}
regular6={c[6]}
regular7={c[7]}

bright0={c[8]}
bright1={c[9]}
bright2={c[10]}
bright3={c[11]}
bright4={c[12]}
bright5={c[13]}
bright6={c[14]}
bright7={c[15]}

[key-bindings]
clipboard-copy=Control+Shift+c
clipboard-paste=Control+Shift+v
search-start=Control+Shift+r
"""
    target_foot_path.write_text(foot_content)

def main():
    if not THEMES_DIR.exists():
        notify("Error", f"No se encontró el directorio de temas: {THEMES_DIR}", urgency="critical")
        return

    # 1. Obtener lista de carpetas de temas excluyendo 'active'
    temas = [
        d.name for d in THEMES_DIR.iterdir()
        if d.is_dir() and d.name != "active"
    ]

    if not temas:
        notify("Error", "No se encontraron carpetas de temas disponibles.", urgency="critical")
        return

    # 2. Menú interactivo Wofi adaptativo
    num_lines = len(temas)
    temas_str = "\n".join(temas)
    
    wofi_proc = subprocess.run(
        ["wofi", "--dmenu", "--prompt", "Selecciona tema global:", "--lines", str(num_lines), "--width", "300"],
        input=temas_str,
        text=True,
        capture_output=True
    )

    tema = wofi_proc.stdout.strip()
    if not tema:
        return  # Selección cancelada por el usuario

    target_dir = THEMES_DIR / tema

    # 3. Detectar fondo de pantalla para Pywal y para awww
    wallpaper = None
    for ext in ["png", "jpg", "jpeg", "webp"]:
        for name in ["fondo", "background"]:
            wp_candidate = target_dir / f"{name}.{ext}"
            if wp_candidate.is_file():
                wallpaper = wp_candidate
                break
        if wallpaper:
            break

    # 4. Procesar con Pywal y construir un foot.ini idéntico al de la paleta extraída
    if wallpaper and shutil.which("wal"):
        subprocess.run(["wal", "-i", str(wallpaper), "-n", "-q"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        target_foot_ini = target_dir / "foot.ini"
        sincronizar_foot_con_wal(target_foot_ini)

    # 5. Validar archivos esenciales
    required_files = [
        "hyprland_theme.lua",
        "waybar_style.css",
        "waybar_config.jsonc",
        "wofi_style.css",
        "foot.ini"
    ]

    for filename in required_files:
        file_path = target_dir / filename
        if not file_path.is_file() or file_path.stat().st_size == 0:
            notify("Tema incompleto", f"A la carpeta '{tema}' le falta el archivo: {filename}", urgency="critical")
            return

    # 6. Enlazar archivos principales a active/ y rutas del sistema
    ACTIVE_DIR.mkdir(parents=True, exist_ok=True)

    mappings = {
        "hyprland_theme.lua": (ACTIVE_DIR / "hyprland_theme.lua", HOME / ".config" / "hypr" / "hyprland_theme.lua"),
        "waybar_style.css": (ACTIVE_DIR / "waybar_style.css", HOME / ".config" / "waybar" / "style.css"),
        "waybar_config.jsonc": (ACTIVE_DIR / "waybar_config.jsonc", HOME / ".config" / "waybar" / "config.jsonc"),
        "wofi_style.css": (ACTIVE_DIR / "wofi_style.css", HOME / ".config" / "wofi" / "style.css"),
        "foot.ini": (ACTIVE_DIR / "foot.ini", HOME / ".config" / "foot" / "foot.ini")
    }

    for key, (active_sym, sys_sym) in mappings.items():
        src_file = target_dir / key
        if src_file.exists():
            if active_sym.is_symlink() or active_sym.exists():
                active_sym.unlink()
            os.symlink(src_file, active_sym)

        if active_sym.exists():
            if sys_sym.is_symlink() or sys_sym.exists():
                sys_sym.unlink()
            sys_sym.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(active_sym, sys_sym)

    # 7. Aplicar el fondo con awww
    if wallpaper:
        awww_check = subprocess.run(["awww", "query"], capture_output=True)
        if awww_check.returncode != 0:
            subprocess.run(["pkill", "-x", "awww-daemon"], stderr=subprocess.DEVNULL)
            uid = os.getuid()
            socket_path = Path(f"/run/user/{uid}")
            for sock in socket_path.glob("wayland-*-awww-daemon.sock"):
                sock.unlink(missing_ok=True)
            
            subprocess.Popen(["awww-daemon"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.3)
        
        subprocess.run(["awww", "img", str(wallpaper), "--transition-type", "grow", "--transition-duration", "2"])

    # 8. Configuraciones de Mako específicas por tema
    mako_configs = {
        "mc_us": "font=JetBrainsMono Nerd Font 10\nbackground-color=#04202eaa\ntext-color=#e1f2fa\nborder-color=#4fb3da\nborder-size=2\nborder-radius=8\ndefault-timeout=5000\n",
        "pixel": "font=JetBrainsMono Nerd Font 10\nbackground-color=#0b2a2aaa\ntext-color=#b7e7ce\nborder-color=#2e9e7e\nborder-size=2\nborder-radius=8\ndefault-timeout=5000\n",
        "cyberpunk": "font=JetBrainsMono Nerd Font 10\nbackground-color=#121218aa\ntext-color=#e0e0e0\nborder-color=#9370db\nborder-size=2\nborder-radius=8\ndefault-timeout=5000\n",
        "cleanwhite": "font=JetBrainsMono Nerd Font 10\nbackground-color=#f0f0f5ee\ntext-color=#2e2e38\nborder-color=#4a4a5a\nborder-size=2\nborder-radius=10\ndefault-timeout=5000\n"
    }

    mako_conf_path = HOME / ".config" / "mako" / "config"
    mako_conf_path.parent.mkdir(parents=True, exist_ok=True)
    
    if tema in mako_configs:
        mako_conf_path.write_text(mako_configs[tema])

    # 9. Recargar servicios del entorno
    subprocess.run(["hyprctl", "reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    subprocess.run(["pkill", "waybar"], stderr=subprocess.DEVNULL)
    with open(os.devnull, "w") as devnull:
        subprocess.Popen(["waybar"], stdout=devnull, stderr=devnull)

    subprocess.run(["pkill", "mako"], stderr=subprocess.DEVNULL)
    time.sleep(0.2)
    with open(os.devnull, "w") as devnull:
        subprocess.Popen(["mako"], stdout=devnull, stderr=devnull)

    notify("Tema Global Aplicado", f"Sincronizado con éxito: {tema}")

if __name__ == "__main__":
    main()