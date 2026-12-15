#!/usr/bin/env python3
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
THEMES_DIR = HOME / ".config" / "hypr" / "themes"
ACTIVE_DIR = THEMES_DIR / "active"

ALL_COMPONENTS = ["wallpaper", "foot", "waybar", "wofi", "hyprland", "mako"]

MAKO_CONFIGS = {
    "mc_us": (
        "font=JetBrainsMono Nerd Font 10\n"
        "background-color=#04202eaa\n"
        "text-color=#e1f2fa\n"
        "border-color=#4fb3da\n"
        "border-size=2\n"
        "border-radius=8\n"
        "default-timeout=5000\n"
    ),
    "pixel": (
        "font=JetBrainsMono Nerd Font 10\n"
        "background-color=#0b2a2aaa\n"
        "text-color=#b7e7ce\n"
        "border-color=#2e9e7e\n"
        "border-size=2\n"
        "border-radius=8\n"
        "default-timeout=5000\n"
    ),
    "cyberpunk": (
        "font=JetBrainsMono Nerd Font 10\n"
        "background-color=#121218aa\n"
        "text-color=#e0e0e0\n"
        "border-color=#9370db\n"
        "border-size=2\n"
        "border-radius=8\n"
        "default-timeout=5000\n"
    ),
    "cleanwhite": (
        "font=JetBrainsMono Nerd Font 10\n"
        "background-color=#f0f0f5ee\n"
        "text-color=#2e2e38\n"
        "border-color=#4a4a5a\n"
        "border-size=2\n"
        "border-radius=10\n"
        "default-timeout=5000\n"
    ),
}


def log(msg: str, level: str = "INFO") -> None:
    """Imprime mensajes claros en consola; errores y avisos salen por stderr."""
    stream = sys.stderr if level in ("WARN", "ERROR") else sys.stdout
    print(f"[{level}] {msg}", file=stream, flush=True)


def notify(title: str, message: str, urgency: str = "normal") -> None:
    """Envía notificaciones de escritorio usando notify-send."""
    if not shutil.which("notify-send"):
        log("notify-send no está disponible; se omite notificación visual.", level="WARN")
        return

    res = subprocess.run(
        ["notify-send", "-u", urgency, title, message],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        log(f"notify-send falló ({res.returncode}): {res.stderr.strip()}", level="WARN")


def run_cmd(cmd: list[str], desc: str, quiet_ok: bool = True) -> bool:
    """Ejecuta un comando externo y reporta si devuelve error."""
    log(f"Ejecutando {desc}: {' '.join(cmd)}")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        log(f"Binario no encontrado para {desc}: {cmd[0]}", level="ERROR")
        return False
    except Exception as exc:
        log(f"Excepción al ejecutar {desc}: {exc}", level="ERROR")
        return False

    if res.returncode != 0:
        err = res.stderr.strip() or res.stdout.strip() or "sin detalle"
        log(f"Falló {desc} (código {res.returncode}): {err}", level="ERROR")
        return False

    if not quiet_ok and res.stdout.strip():
        log(f"Salida {desc}: {res.stdout.strip()}")
    return True


def list_themes() -> list[str]:
    """Devuelve los nombres de carpetas de temas disponibles excluyendo 'active'."""
    if not THEMES_DIR.exists():
        log(f"No existe THEMES_DIR: {THEMES_DIR}", level="ERROR")
        return []
    themes = sorted(
        d.name for d in THEMES_DIR.iterdir()
        if d.is_dir() and d.name != "active"
    )
    log(f"Temas detectados en {THEMES_DIR}: {', '.join(themes) if themes else 'ninguno'}")
    return themes


def pick_theme_wofi(themes: list[str]) -> str | None:
    """Muestra un menú dmenu en Wofi para seleccionar un tema."""
    if not shutil.which("wofi"):
        log("No se encontró 'wofi' en el PATH.", level="ERROR")
        notify("Error", "No se encontró 'wofi' en el sistema.", urgency="critical")
        return None

    log("Abriendo menú Wofi para seleccionar tema...")
    proc = subprocess.run(
        [
            "wofi",
            "--dmenu",
            "--prompt",
            "Selecciona tema global:",
            "--lines",
            str(len(themes)),
            "--width",
            "300",
        ],
        input="\n".join(themes),
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0 and proc.stderr.strip():
        log(f"wofi devolvió código {proc.returncode}: {proc.stderr.strip()}", level="WARN")

    selected = proc.stdout.strip()
    if not selected:
        log("Selección cancelada o vacía en Wofi.")
        return None

    log(f"Tema seleccionado en Wofi: '{selected}'")
    return selected


def find_wallpaper(target_dir: Path) -> Path | None:
    """Busca fondo.{ext} o background.{ext} dentro de la carpeta del tema."""
    for ext in ("png", "jpg", "jpeg", "webp"):
        for stem in ("fondo", "background"):
            candidate = target_dir / f"{stem}.{ext}"
            if candidate.is_file():
                log(f"Fondo encontrado: {candidate}")
                return candidate
    log(f"No se encontró fondo.{ext}/background.{ext} en {target_dir}", level="WARN")
    return None


def link_file(src: Path, active_sym: Path, sys_sym: Path | None = None) -> bool:
    """Actualiza el symlink en ACTIVE_DIR y opcionalmente el symlink final en ~/.config."""
    if not src.is_file() or src.stat().st_size == 0:
        log(f"Archivo fuente inexistente o vacío: {src}", level="ERROR")
        return False

    try:
        ACTIVE_DIR.mkdir(parents=True, exist_ok=True)
        if active_sym.is_symlink() or active_sym.exists():
            active_sym.unlink()
        os.symlink(src, active_sym)
        log(f"Enlazado {active_sym} -> {src}")

        if sys_sym is not None:
            if sys_sym.is_symlink() or sys_sym.exists():
                sys_sym.unlink()
            sys_sym.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(active_sym, sys_sym)
            log(f"Enlazado {sys_sym} -> {active_sym}")
        return True
    except OSError as exc:
        log(f"Error creando enlace simbólico para {src}: {exc}", level="ERROR")
        return False


def build_foot_from_wal(output_path: Path) -> bool:
    """Genera un foot.ini en output_path a partir de ~/.cache/wal/colors sin tocar el tema base."""
    wal_colors_file = HOME / ".cache" / "wal" / "colors"
    if not wal_colors_file.is_file():
        log(f"No existe el archivo de colores de Pywal: {wal_colors_file}", level="WARN")
        return False

    lines = wal_colors_file.read_text().splitlines()
    if len(lines) < 16:
        log(f"Paleta de Pywal incompleta ({len(lines)} líneas, se esperan 16).", level="WARN")
        return False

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
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(foot_content)
        log(f"Generado foot.ini desde Pywal en: {output_path}")
        return True
    except OSError as exc:
        log(f"Error escribiendo foot.ini en {output_path}: {exc}", level="ERROR")
        return False


def apply_wallpaper(target_dir: Path, use_wal: bool) -> bool:
    """Aplica el fondo con awww y opcionalmente genera la paleta de Pywal."""
    wallpaper = find_wallpaper(target_dir)
    if not wallpaper:
        return False

    if use_wal:
        if not shutil.which("wal"):
            log("--use-wal activado pero 'wal' no está instalado.", level="WARN")
        else:
            run_cmd(["wal", "-i", str(wallpaper), "-n", "-q"], "Pywal")

    if not shutil.which("awww"):
        log("'awww' no está instalado; no se puede aplicar el fondo.", level="ERROR")
        return False

    query = subprocess.run(["awww", "query"], capture_output=True, text=True)
    if query.returncode != 0:
        log("awww-daemon no responde; reiniciando daemon y limpiando sockets viejos...", level="WARN")
        subprocess.run(["pkill", "-x", "awww-daemon"], capture_output=True, text=True)
        socket_dir = Path(f"/run/user/{os.getuid()}")
        for sock in socket_dir.glob("wayland-*-awww-daemon.sock"):
            try:
                sock.unlink(missing_ok=True)
                log(f"Socket eliminado: {sock}")
            except OSError as exc:
                log(f"No se pudo borrar socket {sock}: {exc}", level="WARN")

        try:
            subprocess.Popen(
                ["awww-daemon"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            time.sleep(0.3)
            log("awww-daemon iniciado.")
        except Exception as exc:
            log(f"Error iniciando awww-daemon: {exc}", level="ERROR")
            return False

    return run_cmd(
        ["awww", "img", str(wallpaper), "--transition-type", "grow", "--transition-duration", "2"],
        "awww img",
    )


def apply_foot(target_dir: Path, use_wal: bool) -> bool:
    """Aplica foot.ini desde Pywal hacia ACTIVE_DIR o enlaza el foot.ini del tema."""
    active_foot = ACTIVE_DIR / "foot.ini"
    sys_foot = HOME / ".config" / "foot" / "foot.ini"
    theme_foot = target_dir / "foot.ini"

    if use_wal:
        if build_foot_from_wal(active_foot):
            try:
                if sys_foot.is_symlink() or sys_foot.exists():
                    sys_foot.unlink()
                sys_foot.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(active_foot, sys_foot)
                log(f"Enlazado {sys_foot} -> {active_foot} (generado con wal)")
                return True
            except OSError as exc:
                log(f"Error enlazando {sys_foot} hacia {active_foot}: {exc}", level="ERROR")
                return False
        log("No se pudo generar foot.ini desde Pywal; cayendo al foot.ini del tema.", level="WARN")

    return link_file(theme_foot, active_foot, sys_foot)


def apply_waybar(target_dir: Path) -> bool:
    """Enlaza estilo y configuración de Waybar (usa waybar_base.jsonc si el tema no trae config propia)."""
    ok_style = link_file(
        target_dir / "waybar_style.css",
        ACTIVE_DIR / "waybar_style.css",
        HOME / ".config" / "waybar" / "style.css",
    )
    theme_cfg = target_dir / "waybar_config.jsonc"
    fallback_cfg = THEMES_DIR / "waybar_base.jsonc"
    if theme_cfg.is_file():
        cfg_src = theme_cfg
    else:
        log(f"No hay waybar_config.jsonc en {target_dir}; usando base: {fallback_cfg}")
        cfg_src = fallback_cfg

    ok_cfg = link_file(
        cfg_src,
        ACTIVE_DIR / "waybar_config.jsonc",
        HOME / ".config" / "waybar" / "config.jsonc",
    )
    return ok_style and ok_cfg


def apply_wofi(target_dir: Path) -> bool:
    """Enlaza el estilo de Wofi para el tema."""
    return link_file(
        target_dir / "wofi_style.css",
        ACTIVE_DIR / "wofi_style.css",
        HOME / ".config" / "wofi" / "style.css",
    )


def apply_hyprland(target_dir: Path) -> bool:
    """Enlaza el archivo de tema Lua de Hyprland."""
    return link_file(
        target_dir / "hyprland_theme.lua",
        ACTIVE_DIR / "hyprland_theme.lua",
        HOME / ".config" / "hypr" / "hyprland_theme.lua",
    )


def apply_mako(tema: str) -> bool:
    """Escribe la configuración de Mako correspondiente al tema si está definida."""
    config_text = MAKO_CONFIGS.get(tema)
    if not config_text:
        log(f"No hay configuración de Mako definida para el tema '{tema}'.", level="WARN")
        return False

    mako_conf_path = HOME / ".config" / "mako" / "config"
    try:
        mako_conf_path.parent.mkdir(parents=True, exist_ok=True)
        mako_conf_path.write_text(config_text)
        log(f"Configuración de Mako escrita en: {mako_conf_path}")
        return True
    except OSError as exc:
        log(f"Error escribiendo configuración de Mako en {mako_conf_path}: {exc}", level="ERROR")
        return False


def reload_services(applied: set[str]) -> None:
    """Recarga solo los servicios relacionados con los componentes aplicados."""
    if "hyprland" in applied:
        run_cmd(["hyprctl", "reload"], "recarga de Hyprland")

    if "waybar" in applied:
        subprocess.run(["pkill", "waybar"], capture_output=True, text=True)
        try:
            with open(os.devnull, "w") as devnull:
                subprocess.Popen(["waybar"], stdout=devnull, stderr=devnull)
            log("Waybar reiniciado.")
        except Exception as exc:
            log(f"Error reiniciando Waybar: {exc}", level="ERROR")

    if "mako" in applied:
        subprocess.run(["pkill", "mako"], capture_output=True, text=True)
        time.sleep(0.2)
        try:
            with open(os.devnull, "w") as devnull:
                subprocess.Popen(["mako"], stdout=devnull, stderr=devnull)
            log("Mako reiniciado.")
        except Exception as exc:
            log(f"Error reiniciando Mako: {exc}", level="ERROR")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Selector modular de temas para Hyprland.")
    parser.add_argument("--theme", help="Nombre del tema a aplicar sin abrir Wofi.")
    parser.add_argument(
        "--components",
        default="all",
        help="Lista separada por comas (wallpaper,foot,waybar,wofi,hyprland,mako) o 'all'.",
    )
    parser.add_argument(
        "--use-wal",
        action="store_true",
        help="Genera/actualiza paleta con Pywal y escribe foot.ini en active/ sin tocar el tema base.",
    )
    parser.add_argument(
        "--no-reload",
        action="store_true",
        help="Aplica archivos/enlaces sin reiniciar Hyprland, Waybar o Mako.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    themes = list_themes()
    if not themes:
        notify("Error", f"No se encontraron temas en: {THEMES_DIR}", urgency="critical")
        return

    tema = args.theme if args.theme else pick_theme_wofi(themes)
    if not tema:
        return

    target_dir = THEMES_DIR / tema
    if not target_dir.is_dir():
        log(f"La carpeta del tema no existe: {target_dir}", level="ERROR")
        notify("Tema inválido", f"No existe la carpeta del tema '{tema}'.", urgency="critical")
        return

    if args.components.strip().lower() == "all":
        selected_components = list(ALL_COMPONENTS)
    else:
        selected_components = [c.strip().lower() for c in args.components.split(",") if c.strip()]
        invalid = [c for c in selected_components if c not in ALL_COMPONENTS]
        if invalid:
            msg = f"Componentes no reconocidos: {', '.join(invalid)}"
            log(msg, level="ERROR")
            notify("Componentes inválidos", msg, urgency="critical")
            return

    log(f"Aplicando tema '{tema}' con componentes: {', '.join(selected_components)} (use_wal={args.use_wal})")

    applied: set[str] = set()
    for comp in selected_components:
        if comp == "wallpaper" and apply_wallpaper(target_dir, args.use_wal):
            applied.add("wallpaper")
        elif comp == "foot" and apply_foot(target_dir, args.use_wal):
            applied.add("foot")
        elif comp == "waybar" and apply_waybar(target_dir):
            applied.add("waybar")
        elif comp == "wofi" and apply_wofi(target_dir):
            applied.add("wofi")
        elif comp == "hyprland" and apply_hyprland(target_dir):
            applied.add("hyprland")
        elif comp == "mako" and apply_mako(tema):
            applied.add("mako")

    if not args.no_reload:
        reload_services(applied)
    else:
        log("--no-reload activo: se omitió reiniciar servicios.")

    resumen = ", ".join(sorted(applied)) if applied else "ninguno"
    log(f"Proceso finalizado. Aplicados: {resumen}")
    notify("Tema Global Aplicado", f"{tema} ({resumen})")


if __name__ == "__main__":
    main()
