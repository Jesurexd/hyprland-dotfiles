#!/usr/bin/env python3
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

HOME = Path.home()
THEMES_DIR = HOME / ".config" / "hypr" / "themes"
SELECTOR_SCRIPT = Path(__file__).resolve().parent / "selector.py"
LOG_FILE = Path("/tmp/hypr_theme_gui_qt_debug.log")
COMPONENTS = ["wallpaper", "foot", "waybar", "wofi", "hyprland", "mako"]

DEFAULT_PALETTE = {
    "bg": "#151223",
    "panel": "#1d1733",
    "card": "#161226",
    "input": "#110e1c",
    "border": "#9d7be8",
    "accent": "#7c58d6",
    "accent_hover": "#9370eb",
    "text": "#f3eeff",
    "muted": "#d6c3ff",
}


def build_qss(pal: dict[str, str]) -> str:
    return f"""
QMainWindow, QDialog {{
    background-color: {pal["bg"]};
    color: {pal["text"]};
}}
QFrame#PanelBox {{
    background-color: {pal["panel"]};
    border-radius: 14px;
    border: 2px solid {pal["border"]};
}}
QFrame#PreviewCard {{
    background-color: {pal["card"]};
    border-radius: 12px;
    border: 1px solid {pal["border"]};
}}
QLabel {{
    color: {pal["text"]};
}}
QLabel#PanelTitle {{
    font-size: 12px;
    font-weight: bold;
    color: {pal["muted"]};
}}
QListWidget {{
    background-color: {pal["input"]};
    color: {pal["text"]};
    border-radius: 9px;
    border: 1px solid {pal["border"]};
    padding: 3px;
    outline: none;
}}
QListWidget::item {{
    padding: 5px 8px;
    border-radius: 6px;
    border: 1px solid transparent;
    margin: 1px 0px;
}}
QListWidget::item:hover {{
    background-color: {pal["panel"]};
    border: 1px solid {pal["border"]};
}}
QListWidget::item:selected {{
    background-color: {pal["accent"]};
    border: 1px solid {pal["muted"]};
    color: #ffffff;
    font-weight: bold;
}}
QCheckBox {{
    color: {pal["text"]};
    spacing: 6px;
    font-size: 11px;
}}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border-radius: 4px;
    border: 1px solid {pal["border"]};
    background-color: {pal["input"]};
}}
QCheckBox::indicator:hover {{
    border: 1px solid {pal["muted"]};
}}
QCheckBox::indicator:checked {{
    background-color: {pal["accent"]};
    border: 2px solid {pal["muted"]};
}}
QPushButton {{
    background-color: {pal["card"]};
    color: {pal["text"]};
    border-radius: 8px;
    border: 1px solid {pal["border"]};
    padding: 4px 8px;
    font-size: 11px;
}}
QPushButton:hover {{
    background-color: {pal["accent"]};
    border: 1px solid {pal["muted"]};
    color: #ffffff;
}}
QPushButton:pressed {{
    background-color: {pal["accent_hover"]};
    color: #ffffff;
}}
QPushButton#ApplyBtn {{
    background-color: {pal["accent"]};
    border: 1px solid {pal["muted"]};
    color: #ffffff;
    font-weight: bold;
    padding: 5px 10px;
}}
QPushButton#ApplyBtn:hover {{
    background-color: {pal["accent_hover"]};
}}
QPushButton#ExitBtn {{
    background-color: {pal["card"]};
    border: 1px solid {pal["border"]};
    color: {pal["muted"]};
    font-weight: bold;
    padding: 4px 8px;
}}
QPushButton#ExitBtn:hover {{
    background-color: {pal["accent"]};
    border: 1px solid {pal["muted"]};
    color: #ffffff;
}}
QLineEdit, QDoubleSpinBox, QPlainTextEdit {{
    background-color: {pal["input"]};
    color: {pal["text"]};
    border: 1px solid {pal["border"]};
    border-radius: 8px;
    padding: 4px 8px;
}}
"""


def hex_luminance(hex_str: str) -> float:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def blend_hex(c1: str, c2: str, ratio: float) -> str:
    h1, h2 = c1.lstrip("#"), c2.lstrip("#")
    r1, g1, b1 = (int(h1[i : i + 2], 16) for i in (0, 2, 4))
    r2, g2, b2 = (int(h2[i : i + 2], 16) for i in (0, 2, 4))
    r = round(r1 + (r2 - r1) * ratio)
    g = round(g1 + (g2 - g1) * ratio)
    b = round(b1 + (b2 - b1) * ratio)
    return f"#{r:02X}{g:02X}{b:02X}"


def derive_palette(colors: list[str]) -> dict[str, str]:
    if not colors:
        return dict(DEFAULT_PALETTE)
    sorted_by_lum = sorted(colors, key=hex_luminance)
    darkest = sorted_by_lum[0]
    brightest = sorted_by_lum[-1]

    bg = darkest if hex_luminance(darkest) < 0.28 else DEFAULT_PALETTE["bg"]

    candidates = [c for c in colors if 0.10 <= hex_luminance(c) <= 0.85]
    if not candidates:
        candidates = [c for c in sorted_by_lum if c != darkest] or list(sorted_by_lum)

    def chroma(h: str) -> int:
        hx = h.lstrip("#")
        rgb = [int(hx[i : i + 2], 16) for i in (0, 2, 4)]
        return max(rgb) - min(rgb)

    accent = max(candidates, key=chroma)
    border = accent
    panel = blend_hex(bg, accent, 0.18) if hex_luminance(bg) < 0.25 else DEFAULT_PALETTE["panel"]
    card = blend_hex(bg, accent, 0.08) if hex_luminance(bg) < 0.25 else bg
    muted = brightest if hex_luminance(brightest) >= 0.45 else DEFAULT_PALETTE["muted"]

    return {
        "bg": bg,
        "panel": panel,
        "card": card,
        "input": bg,
        "border": border,
        "accent": accent,
        "accent_hover": muted,
        "text": DEFAULT_PALETTE["text"],
        "muted": muted,
    }


def detect_active_theme(themes: list[str]) -> str | None:
    active_dir = THEMES_DIR / "active"
    if not active_dir.exists():
        return None
    theme_set = set(themes)
    for rel in ("foot.ini", "waybar_style.css", "wofi_style.css", "hyprland_theme.lua"):
        p = active_dir / rel
        if p.is_symlink():
            try:
                target = p.resolve()
            except OSError:
                continue
            for part in target.parts:
                if part in theme_set:
                    return part
    return None


def list_themes() -> list[str]:
    if not THEMES_DIR.exists():
        return []
    return sorted(
        d.name for d in THEMES_DIR.iterdir()
        if d.is_dir() and d.name != "active"
    )


def find_preview_image(theme_dir: Path) -> tuple[Path | None, str]:
    exts = (".png", ".jpg", ".jpeg", ".webp")
    for ext in exts:
        candidate = theme_dir / f"preview{ext}"
        if candidate.is_file():
            return candidate, "custom_preview"
    for ext in exts:
        candidate = theme_dir / f"fondo{ext}"
        if candidate.is_file():
            return candidate, f"preview por defecto ({candidate.name})"
    return None, "sin imagen"


def extract_theme_colors(theme_dir: Path) -> list[str]:
    colors: list[str] = []
    seen: set[str] = set()
    hex_re = re.compile(r"#[0-9a-fA-F]{6}\b")
    for rel in ("foot.ini", "waybar_style.css", "wofi_style.css"):
        path = theme_dir / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        for match in hex_re.findall(text):
            norm = match.upper()
            if norm not in seen:
                seen.add(norm)
                colors.append(norm)
            if len(colors) >= 6:
                return colors
    return colors


class ImageViewerDialog(QDialog):
    def __init__(self, img_path: Path, title_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title_text)
        self.resize(960, 560)
        self._orig_pixmap = QPixmap(str(img_path))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(6)

        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.img_label.mousePressEvent = lambda _e: self.accept()  # type: ignore[method-assign]
        lay.addWidget(self.img_label, stretch=1)

        hint = QLabel("Clic en la imagen o Esc para cerrar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(hint)

        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.accept)
        self._rescale()

    def _rescale(self) -> None:
        if self._orig_pixmap.isNull():
            self.img_label.setText("No se pudo cargar la imagen")
            return
        target_w = max(320, self.img_label.width() if self.img_label.width() > 50 else 920)
        target_h = max(200, self.img_label.height() if self.img_label.height() > 50 else 500)
        scaled = self._orig_pixmap.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.img_label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._rescale()


class AdvancedDialog(QDialog):
    def __init__(self, parent: "ThemeSelectorQt") -> None:
        super().__init__(parent)
        self.parent_win = parent
        self.setWindowTitle("Configuración avanzada y Debug")
        self.resize(540, 480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(7)

        root_dir_row = QHBoxLayout()
        root_dir_row.addWidget(QLabel("Carpeta raíz de temas:"))
        root_dir_row.addStretch()
        btn_open_root = QPushButton("Abrir carpeta temas")
        btn_open_root.clicked.connect(self.on_open_themes_root)
        root_dir_row.addWidget(btn_open_root)
        layout.addLayout(root_dir_row)

        layout.addWidget(QLabel("Opciones de ejecución"))
        layout.addWidget(parent.chk_wal)
        layout.addWidget(parent.chk_no_reload)

        spin_row = QHBoxLayout()
        spin_row.addWidget(QLabel("Referencia transición (seg):"))
        self.spin_dur = QDoubleSpinBox()
        self.spin_dur.setRange(0.0, 10.0)
        self.spin_dur.setSingleStep(0.5)
        self.spin_dur.setValue(parent.transition_duration)
        self.spin_dur.valueChanged.connect(self.on_dur_changed)
        spin_row.addStretch()
        spin_row.addWidget(self.spin_dur)
        layout.addLayout(spin_row)

        layout.addWidget(QLabel("Añadir tema nuevo"))
        self.entry_name = QLineEdit()
        self.entry_name.setPlaceholderText("Nombre del tema (ej. nord_dark)")
        layout.addWidget(self.entry_name)

        self.chosen_wall: Path | None = None
        btn_pick = QPushButton("Elegir imagen de fondo (opcional)")
        btn_pick.clicked.connect(self.on_pick_wall)
        self.lbl_wall = QLabel("Fondo: ninguno seleccionado")
        btn_create = QPushButton("Crear carpeta de tema")
        btn_create.clicked.connect(self.on_create_theme)
        layout.addWidget(btn_pick)
        layout.addWidget(self.lbl_wall)
        layout.addWidget(btn_create)

        dbg_hdr = QHBoxLayout()
        dbg_hdr.addWidget(QLabel("Debug / Registro de sesión"))
        dbg_hdr.addStretch()
        btn_clear = QPushButton("Limpiar log")
        btn_clear.clicked.connect(self.on_clear_log)
        btn_foot = QPushButton("Abrir Foot interactivo")
        btn_foot.clicked.connect(self.on_open_foot)
        dbg_hdr.addWidget(btn_clear)
        dbg_hdr.addWidget(btn_foot)
        layout.addLayout(dbg_hdr)

        self.lbl_adv_status = QLabel("")
        layout.addWidget(self.lbl_adv_status)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlainText("\n".join(parent.log_lines))
        layout.addWidget(self.log_box, stretch=1)

        btn_close = QPushButton("Cerrar")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)

    def on_open_themes_root(self) -> None:
        THEMES_DIR.mkdir(parents=True, exist_ok=True)
        opener = shutil.which("xdg-open")
        if not opener:
            self.lbl_adv_status.setText("No se encontró 'xdg-open'.")
            return
        subprocess.Popen([opener, str(THEMES_DIR)], start_new_session=True)
        self.lbl_adv_status.setText(f"Abierto: {THEMES_DIR}")

    def refresh_log(self) -> None:
        self.log_box.setPlainText("\n".join(self.parent_win.log_lines))
        sb = self.log_box.verticalScrollBar()
        sb.setValue(sb.maximum())

    def on_dur_changed(self, val: float) -> None:
        self.parent_win.transition_duration = val
        self.parent_win.append_log(f"[INFO] Duración de referencia ajustada a {val:.1f}s")
        self.refresh_log()

    def on_pick_wall(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de fondo",
            str(THEMES_DIR if THEMES_DIR.exists() else HOME),
            "Imágenes (*.png *.jpg *.jpeg *.webp);;Todos los archivos (*)",
        )
        if file_path:
            self.chosen_wall = Path(file_path)
            self.lbl_wall.setText(f"Fondo: {self.chosen_wall.name}")

    def on_create_theme(self) -> None:
        raw = self.entry_name.text().strip()
        safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", raw)
        if not safe_name or safe_name == "active":
            self.lbl_adv_status.setText("Nombre inválido o reservado.")
            return
        new_dir = THEMES_DIR / safe_name
        if new_dir.exists():
            self.lbl_adv_status.setText(f"El tema '{safe_name}' ya existe.")
            return
        new_dir.mkdir(parents=True, exist_ok=True)
        if self.chosen_wall and self.chosen_wall.is_file():
            ext = self.chosen_wall.suffix.lower() or ".png"
            dest = new_dir / f"fondo{ext}"
            shutil.copy2(self.chosen_wall, dest)
            self.parent_win.append_log(f"[INFO] Copiado {self.chosen_wall.name} -> {dest}")
        self.parent_win.append_log(f"[OK] Creado tema '{safe_name}' en {new_dir}")
        self.parent_win.refresh_themes(select_name=safe_name)
        self.lbl_adv_status.setText(f"Creado '{safe_name}'.")
        self.refresh_log()

    def on_clear_log(self) -> None:
        self.parent_win.log_lines.clear()
        LOG_FILE.write_text("", encoding="utf-8")
        self.refresh_log()
        self.lbl_adv_status.setText("Log limpiado.")

    def on_open_foot(self) -> None:
        if not shutil.which("foot"):
            self.lbl_adv_status.setText("'foot' no está en el PATH.")
            return
        if not LOG_FILE.exists():
            LOG_FILE.write_text("", encoding="utf-8")
        shell_cmd = (
            f"cat '{LOG_FILE}'; "
            f"(tail -n 0 -f '{LOG_FILE}' 2>/dev/null) & "
            f"TAIL_PID=$!; "
            f"trap 'kill $TAIL_PID 2>/dev/null; echo \"[Seguimiento detenido; shell listo]\"' INT; "
            f"exec ${{SHELL:-/bin/sh}}"
        )
        subprocess.Popen(
            ["foot", "-T", "ThemeDebug", "sh", "-c", shell_cmd],
            start_new_session=True,
        )
        self.lbl_adv_status.setText("Foot abierto (Ctrl+C detiene el tail y deja el shell libre).")

    def done(self, result: int) -> None:
        self.parent_win.restore_mode_checks()
        super().done(result)


class ThemeSelectorQt(QMainWindow):
    def __init__(self, themes: list[str]) -> None:
        super().__init__()
        self.setWindowTitle("Selector de Temas - Hyprland (Qt)")
        self.themes = themes
        self.transition_duration = 2.0
        self.current_img_path: Path | None = None
        self._orig_preview_pm: QPixmap | None = None
        self.current_theme_name: str = ""
        self.comp_checks: dict[str, QCheckBox] = {}
        self.log_lines: list[str] = [
            f"Motor: {SELECTOR_SCRIPT}",
            f"Temas detectados: {', '.join(self.themes)}",
        ]
        LOG_FILE.write_text("\n".join(self.log_lines) + "\n", encoding="utf-8")

        self.chk_wal = QCheckBox("Pywal (--use-wal)")
        self.chk_no_reload = QCheckBox("Sin recargar (--no-reload)")

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # Columna 1: Temas globales
        left_frame = QFrame()
        left_frame.setObjectName("PanelBox")
        left_frame.setFixedWidth(160)
        left_lay = QVBoxLayout(left_frame)
        left_lay.setContentsMargins(10, 10, 10, 10)
        left_lay.setSpacing(6)

        lbl_t = QLabel("TEMAS GLOBALES")
        lbl_t.setObjectName("PanelTitle")
        left_lay.addWidget(lbl_t)

        self.theme_list = QListWidget()
        self.theme_list.currentRowChanged.connect(self.on_theme_changed)
        left_lay.addWidget(self.theme_list)
        root.addWidget(left_frame)

        # Columna 2: Vista previa y paleta
        mid_frame = QFrame()
        mid_frame.setObjectName("PanelBox")
        mid_lay = QVBoxLayout(mid_frame)
        mid_lay.setContentsMargins(10, 10, 10, 10)
        mid_lay.setSpacing(6)

        lbl_p = QLabel("VISTA PREVIA (CLIC PARA AMPLIAR)")
        lbl_p.setObjectName("PanelTitle")
        mid_lay.addWidget(lbl_p)

        card_frame = QFrame()
        card_frame.setObjectName("PreviewCard")
        card_lay = QVBoxLayout(card_frame)
        card_lay.setContentsMargins(8, 8, 8, 8)
        card_lay.setSpacing(5)

        self.preview_lbl = QLabel("Sin vista previa")
        self.preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_lbl.setMinimumSize(280, 160)
        self.preview_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_lbl.installEventFilter(self)
        card_lay.addWidget(self.preview_lbl, stretch=1)

        self.preview_info = QLabel("")
        self.preview_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_info.setStyleSheet("font-size: 10px;")
        card_lay.addWidget(self.preview_info)

        self.palette_lay = QHBoxLayout()
        self.palette_lay.setSpacing(5)
        card_lay.addLayout(self.palette_lay)
        mid_lay.addWidget(card_frame, stretch=1)

        root.addWidget(mid_frame, stretch=1)

        # Columna 3: Componentes y acciones compactas
        right_frame = QFrame()
        right_frame.setObjectName("PanelBox")
        right_frame.setFixedWidth(215)
        right_lay = QVBoxLayout(right_frame)
        right_lay.setContentsMargins(10, 10, 10, 10)
        right_lay.setSpacing(5)

        lbl_c = QLabel("COMPONENTES")
        lbl_c.setObjectName("PanelTitle")
        right_lay.addWidget(lbl_c)

        toggle_row = QHBoxLayout()
        toggle_row.setSpacing(5)
        btn_all = QPushButton("Todos")
        btn_all.clicked.connect(lambda: self.set_all_comps(True))
        btn_none = QPushButton("Ninguno")
        btn_none.clicked.connect(lambda: self.set_all_comps(False))
        toggle_row.addWidget(btn_all)
        toggle_row.addWidget(btn_none)
        right_lay.addLayout(toggle_row)

        for comp in COMPONENTS:
            chk = QCheckBox(comp)
            chk.setChecked(True)
            self.comp_checks[comp] = chk
            right_lay.addWidget(chk)

        self.mode_lay = QVBoxLayout()
        self.mode_lay.setSpacing(3)
        right_lay.addLayout(self.mode_lay)
        self.restore_mode_checks()

        self.status_lbl = QLabel("Listo")
        self.status_lbl.setWordWrap(True)
        right_lay.addWidget(self.status_lbl)

        right_lay.addStretch()

        btn_apply = QPushButton("Aplicar")
        btn_apply.setObjectName("ApplyBtn")
        btn_apply.clicked.connect(self.on_apply)
        right_lay.addWidget(btn_apply)

        bottom_actions = QHBoxLayout()
        bottom_actions.setSpacing(5)
        btn_adv = QPushButton("Avanzados")
        btn_adv.clicked.connect(self.on_open_advanced)
        btn_exit = QPushButton("Salir")
        btn_exit.setObjectName("ExitBtn")
        btn_exit.clicked.connect(self.close)
        bottom_actions.addWidget(btn_adv, stretch=1)
        bottom_actions.addWidget(btn_exit, stretch=1)
        right_lay.addLayout(bottom_actions)

        root.addWidget(right_frame)

        initial_theme = detect_active_theme(self.themes) or (self.themes[0] if self.themes else None)
        self.populate_themes(select_name=initial_theme)

        self.setMinimumSize(840, 450)
        self.resize(840, 450)

    def _refresh_preview_pixmap(self) -> None:
        if not self._orig_preview_pm or self._orig_preview_pm.isNull():
            return
        w = max(240, self.preview_lbl.width() - 8)
        h = max(140, self.preview_lbl.height() - 8)
        scaled = self._orig_preview_pm.scaled(
            w,
            h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_lbl.setPixmap(scaled)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._refresh_preview_pixmap()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.preview_lbl and event.type() == QEvent.Type.MouseButtonPress:
            if self.current_img_path and self.current_img_path.is_file():
                dlg = ImageViewerDialog(
                    self.current_img_path,
                    f"Vista previa ampliada — {self.current_theme_name}",
                    self,
                )
                dlg.exec()
                return True
        return super().eventFilter(obj, event)

    def restore_mode_checks(self) -> None:
        for chk in (self.chk_wal, self.chk_no_reload):
            chk.setParent(self.mode_lay.parentWidget())
            self.mode_lay.addWidget(chk)
            chk.show()

    def populate_themes(self, select_name: str | None = None) -> None:
        self.theme_list.clear()
        for name in self.themes:
            self.theme_list.addItem(name)
        if self.themes:
            idx = self.themes.index(select_name) if (select_name in self.themes) else 0
            self.theme_list.setCurrentRow(idx)
            self.update_preview(self.themes[idx])

    def refresh_themes(self, select_name: str | None = None) -> None:
        self.themes = list_themes()
        self.populate_themes(select_name=select_name)

    def update_palette(self, theme_dir: Path, colors: list[str]) -> None:
        while self.palette_lay.count():
            item = self.palette_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        if not colors:
            self.palette_lay.addWidget(QLabel("Sin colores hex detectados"))
            return

        for hex_col in colors:
            lbl = QLabel(hex_col)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            fg = "#111111" if hex_luminance(hex_col) > 0.55 else "#ffffff"
            lbl.setStyleSheet(
                f"background-color: {hex_col}; color: {fg}; border-radius: 5px; padding: 2px 3px; font-size: 9px;"
            )
            self.palette_lay.addWidget(lbl, stretch=1)

    def update_preview(self, theme_name: str) -> None:
        self.current_theme_name = theme_name
        theme_dir = THEMES_DIR / theme_name
        colors = extract_theme_colors(theme_dir)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(build_qss(derive_palette(colors)))

        img_path, source_kind = find_preview_image(theme_dir)
        self.current_img_path = img_path
        if img_path:
            pm = QPixmap(str(img_path))
            if not pm.isNull():
                self._orig_preview_pm = pm
                self._refresh_preview_pixmap()
                if source_kind == "custom_preview":
                    self.preview_info.setText("")
                    self.preview_info.hide()
                else:
                    self.preview_info.setText(source_kind)
                    self.preview_info.show()
            else:
                self._orig_preview_pm = None
                self.preview_lbl.clear()
                self.preview_lbl.setText("No se pudo cargar imagen")
                self.preview_info.setText("")
                self.preview_info.hide()
        else:
            self._orig_preview_pm = None
            self.preview_lbl.clear()
            self.preview_lbl.setText("Sin vista previa")
            self.preview_info.setText("")
            self.preview_info.hide()
        self.update_palette(theme_dir, colors)

    def on_theme_changed(self, row: int) -> None:
        if 0 <= row < len(self.themes):
            self.update_preview(self.themes[row])

    def set_all_comps(self, state: bool) -> None:
        for chk in self.comp_checks.values():
            chk.setChecked(state)

    def append_log(self, text: str) -> None:
        new_lines: list[str] = []
        for line in text.splitlines():
            clean = line.rstrip()
            if clean:
                self.log_lines.append(clean)
                new_lines.append(clean)
        if new_lines:
            with LOG_FILE.open("a", encoding="utf-8") as fh:
                fh.write("\n".join(new_lines) + "\n")

    def on_open_advanced(self) -> None:
        dlg = AdvancedDialog(self)
        dlg.exec()

    def on_apply(self) -> None:
        row = self.theme_list.currentRow()
        if row < 0 or row >= len(self.themes):
            self.status_lbl.setText("Selecciona un tema primero.")
            return
        theme = self.themes[row]
        selected = [c for c, chk in self.comp_checks.items() if chk.isChecked()]
        if not selected:
            self.status_lbl.setText("Marca al menos un componente.")
            return

        comp_arg = "all" if len(selected) == len(COMPONENTS) else ",".join(selected)
        cmd = ["python3", str(SELECTOR_SCRIPT), "--theme", theme, "--components", comp_arg]
        if self.chk_wal.isChecked():
            cmd.append("--use-wal")
        if self.chk_no_reload.isChecked():
            cmd.append("--no-reload")

        self.status_lbl.setText(f"Aplicando {theme}...")
        self.append_log("----------------------------------------")
        self.append_log(f"[CMD] {' '.join(cmd)}")

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.stdout.strip():
            self.append_log(proc.stdout.strip())
        if proc.stderr.strip():
            self.append_log(proc.stderr.strip())

        if proc.returncode == 0:
            self.status_lbl.setText("Listo")
            self.append_log("[OK] Finalizado con código 0.")
        else:
            self.status_lbl.setText(f"Error (código {proc.returncode})")
            self.append_log(f"[ERROR] Finalizado con código {proc.returncode}.")


def main() -> None:
    if not SELECTOR_SCRIPT.is_file():
        print(f"[ERROR] No se encontró selector.py en {SELECTOR_SCRIPT}", file=sys.stderr)
        sys.exit(1)

    themes = list_themes()
    if not themes:
        print(f"[ERROR] No se encontraron temas en {THEMES_DIR}", file=sys.stderr)
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setStyleSheet(build_qss(DEFAULT_PALETTE))
    win = ThemeSelectorQt(themes)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
