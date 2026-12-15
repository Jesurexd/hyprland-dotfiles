#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TARGET_HYPR="$HOME/.config/hypr"
TARGET_THEMES="$TARGET_HYPR/themes"
BACKUP_DIR="$HOME/.config/hypr_backup_$(date +%Y%m%d_%H%M%S)"

# Mapeo de comandos/módulos a paquetes típicos en Arch Linux
declare -A CMD_TO_PKG=(
  [python3]="python"
  [foot]="foot"
  [awww]="awww"
  [waybar]="waybar"
  [wofi]="wofi"
  [mako]="mako"
  [hyprctl]="hyprland"
  [xdg-open]="xdg-utils"
)

echo "=== Instalador de Temas Hyprland ==="
echo "Origen : $SCRIPT_DIR"
echo "Destino: $TARGET_HYPR"
echo

# 1. Detectar dependencias faltantes sin reinstalar las existentes
missing_pkgs=()
for cmd in python3 foot awww waybar wofi mako hyprctl xdg-open; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "[OK] $cmd disponible"
  else
    pkg="${CMD_TO_PKG[$cmd]}"
    echo "[FALTA] $cmd (paquete sugerido: $pkg)"
    missing_pkgs+=("$pkg")
  fi
done

if python3 -c "import PyQt6" >/dev/null 2>&1; then
  echo "[OK] PyQt6 disponible"
else
  echo "[FALTA] PyQt6 (paquete sugerido: python-pyqt6)"
  missing_pkgs+=("python-pyqt6")
fi

# Deduplicar paquetes faltantes preservando orden
unique_missing=()
if [ "${#missing_pkgs[@]}" -gt 0 ]; then
  for pkg in "${missing_pkgs[@]}"; do
    already=0
    for u in "${unique_missing[@]:-}"; do
      [ "$u" = "$pkg" ] && already=1 && break
    done
    [ "$already" -eq 0 ] && unique_missing+=("$pkg")
  done
fi

if [ "${#unique_missing[@]}" -gt 0 ]; then
  echo
  echo "Paquetes faltantes detectados: ${unique_missing[*]}"
  if command -v pacman >/dev/null 2>&1; then
    read -r -p "¿Deseas instalar solo los paquetes faltantes con pacman? [s/N]: " install_deps
    install_deps="${install_deps:-n}"
    case "$install_deps" in
      [sS]|[sS][iI]|[yY]|[yY][eE][sS])
        sudo pacman -S --needed "${unique_missing[@]}"
        ;;
      *)
        echo "[INFO] Se omitió la instalación automática de paquetes."
        ;;
    esac
  else
    echo "[AVISO] 'pacman' no está disponible; instala manualmente: ${unique_missing[*]}"
  fi
else
  echo "[OK] Todas las dependencias requeridas ya están instaladas."
fi

# 2. Respaldar configuración actual si existe
backed_up=0
if [ -e "$TARGET_HYPR" ]; then
  mkdir -p "$BACKUP_DIR"
  cp -a "$TARGET_HYPR/." "$BACKUP_DIR/" 2>/dev/null || true
  backed_up=1
  echo "[OK] Respaldo creado en: $BACKUP_DIR"
fi

mkdir -p "$TARGET_THEMES" "$TARGET_THEMES/active"

# 3. Sincronizar temas y scripts y limpiar symlinks heredados con /home/*
if [ -d "$SCRIPT_DIR/themes" ]; then
  for item in "$SCRIPT_DIR/themes/"*; do
    name="$(basename "$item")"
    [ "$name" = "__pycache__" ] && continue
    [ "$name" = "active" ] && continue
    rm -rf "${TARGET_THEMES:?}/$name"
    cp -a "$item" "$TARGET_THEMES/$name"
  done
  find "$TARGET_THEMES" -type l -lname "/home/*" -delete
  echo "[OK] Temas y scripts sincronizados en $TARGET_THEMES"
else
  echo "[ERROR] No se encontró $SCRIPT_DIR/themes" >&2
  exit 1
fi

# 4. Preguntar si integrar hyprland.lua o conservar la config de la PC
echo
echo "¿Qué deseas hacer con hyprland.lua?"
echo "  1) Integrar mi hyprland.lua en $TARGET_HYPR/hyprland.lua"
echo "  2) Conservar la configuración de Hyprland que ya trae esta PC (deja hyprland.lua.example)"
read -r -p "Elige [1/2] (por defecto 2): " choice
choice="${choice:-2}"

if [ "$choice" = "1" ] && [ -f "$SCRIPT_DIR/hyprland.lua" ]; then
  cp -f "$SCRIPT_DIR/hyprland.lua" "$TARGET_HYPR/hyprland.lua"
  echo "[OK] Integrado hyprland.lua en $TARGET_HYPR/hyprland.lua"
else
  echo "[INFO] Se conserva la configuración de Hyprland existente en $TARGET_HYPR."
  if [ -f "$SCRIPT_DIR/hyprland.lua" ]; then
    cp -f "$SCRIPT_DIR/hyprland.lua" "$TARGET_HYPR/hyprland.lua.example"
    echo "[INFO] Referencia guardada en $TARGET_HYPR/hyprland.lua.example"
  fi
fi

# 5. Inicializar enlaces activos dinámicos para el usuario actual ($HOME)
if [ -f "$TARGET_THEMES/selector.py" ] && [ -d "$TARGET_THEMES/cleanwhite" ]; then
  python3 "$TARGET_THEMES/selector.py" --theme cleanwhite --components all --no-reload || true
fi

if [ "$backed_up" -eq 1 ]; then
  echo
  echo "Respaldo disponible en: $BACKUP_DIR"
fi
echo "Instalación completada."
