#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TARGET_HYPR="$HOME/.config/hypr"
TARGET_THEMES="$TARGET_HYPR/themes"
BACKUP_DIR="$HOME/.config/hypr_backup_$(date +%Y%m%d_%H%M%S)"

echo "=== Instalador de Temas Hyprland ==="
echo "Origen : $SCRIPT_DIR"
echo "Destino: $TARGET_HYPR"
echo

# 1. Verificar dependencias mínimas
missing=()
for cmd in python3 foot awww waybar wofi mako hyprctl; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    missing+=("$cmd")
  fi
done

if ! python3 -c "import PyQt6" >/dev/null 2>&1; then
  missing+=("python3-pyqt6")
fi

if [ "${#missing[@]}" -gt 0 ]; then
  echo "[AVISO] Faltan dependencias o paquetes: ${missing[*]}"
  echo "        Instálalos en Arch con pacman antes de usar todas las funciones."
else
  echo "[OK] Dependencias principales verificadas."
fi

# 2. Respaldar config actual de Hyprland si existe
backed_up=0
if [ -e "$TARGET_HYPR" ]; then
  mkdir -p "$BACKUP_DIR"
  cp -a "$TARGET_HYPR/." "$BACKUP_DIR/" 2>/dev/null || true
  backed_up=1
  echo "[OK] Respaldo creado en: $BACKUP_DIR"
fi

mkdir -p "$TARGET_THEMES" "$TARGET_THEMES/active"

# 3. Copiar temas y scripts (excluyendo __pycache__ y .git)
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

# 4. Preguntar si integrar tu hyprland.lua o conservar el de la PC
echo
echo "¿Qué deseas hacer con hyprland.lua?"
echo "  1) Integrar mi hyprland.lua (reemplaza ~/.config/hypr/hyprland.lua tras respaldo)"
echo "  2) Conservar el hyprland.lua / config que ya trae esta PC (no sobrescribe hyprland.lua)"
read -r -p "Elige [1/2] (por defecto 2): " choice
choice="${choice:-2}"

if [ "$choice" = "1" ] && [ -f "$SCRIPT_DIR/hyprland.lua" ]; then
  cp -f "$SCRIPT_DIR/hyprland.lua" "$TARGET_HYPR/hyprland.lua"
  echo "[OK] Integrado hyprland.lua desde $SCRIPT_DIR/hyprland.lua"
else
  echo "[INFO] Se conserva la configuración principal de Hyprland existente en $TARGET_HYPR."
  if [ -f "$SCRIPT_DIR/hyprland.lua" ]; then
    cp -f "$SCRIPT_DIR/hyprland.lua" "$TARGET_HYPR/hyprland.lua.example"
    echo "[INFO] Tu archivo de referencia quedó guardado como $TARGET_HYPR/hyprland.lua.example"
  fi
fi

# 5. Inicializar tema limpio usando selector.py (genera symlinks dinámicos con $HOME)
if [ -f "$TARGET_THEMES/selector.py" ] && [ -d "$TARGET_THEMES/cleanwhite" ]; then
  python3 "$TARGET_THEMES/selector.py" --theme cleanwhite --components all --no-reload || true
fi

if [ "$backed_up" -eq 1 ]; then
  echo
  echo "Nota: Si algo no te convence, tu respaldo anterior está en: $BACKUP_DIR"
fi
echo "Instalación terminada."
