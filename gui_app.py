import json
import math
import os
import subprocess
import sys
from datetime import datetime, timedelta
from fpdf import FPDF
from PyQt6.QtCore import (
    QDate,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QTime,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)
from qframelesswindow import FramelessWindow, TitleBar

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USER_CONFIG_PATH = os.path.join(BASE_DIR, "user_config.json")
USERS_DB_PATH = os.path.join(BASE_DIR, "users.json")
DATA_JSON_PATH = os.path.join(BASE_DIR, "data.json")
CONFIG_JSON_PATH = os.path.join(BASE_DIR, "config.json")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
DS_CORE_EXE = os.path.join(BASE_DIR, "ds_core.exe")
DS_CORE_CPP = os.path.join(BASE_DIR, "ds_core.cpp")


def format_time(decimal_hours: float) -> str:
    mins = int(round(float(decimal_hours) * 60))
    return f"{mins // 60}h {mins % 60}m"


def _ensure_cpp_backend() -> bool:
    """Compile ds_core.cpp once if ds_core.exe is missing."""
    if os.path.exists(DS_CORE_EXE):
        return True
    if not os.path.exists(DS_CORE_CPP):
        return False
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    gpp_candidates = [
        "g++",
        r"C:\Program Files (x86)\Embarcadero\Dev-Cpp\TDM-GCC-64\bin\g++.exe",
    ]
    for compiler in gpp_candidates:
        try:
            res = subprocess.run(
                [compiler, "-std=c++11", "ds_core.cpp", "-o", "ds_core.exe"],
                cwd=BASE_DIR,
                capture_output=True,
                text=True,
                creationflags=flags,
                check=False,
            )
            if res.returncode == 0 and os.path.exists(DS_CORE_EXE):
                return True
        except OSError:
            continue
    return False


def run_cpp_command(command_args):
    """Execute ds_core.exe with given arguments and wait for completion."""
    if not _ensure_cpp_backend():
        return False, "ds_core.exe not found"
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            [DS_CORE_EXE] + list(command_args),
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            creationflags=flags,
            check=False,
        )
        return result.returncode == 0, (result.stdout or result.stderr or "").strip()
    except OSError as exc:
        return False, str(exc)


def load_users_db() -> list:
    if not os.path.exists(USERS_DB_PATH):
        return []
    try:
        with open(USERS_DB_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_users_db(users: list):
    with open(USERS_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


# ============================================================================
# Theme QSS Builder (Light Mode & Dark Mode Glassmorphism)
# ============================================================================
def build_qss(mode: str = "Light Mode") -> str:
    if mode == "Dark Mode":
        text_main = "#FFFFFF"
        text_sec = "#E0E0E0"
        card_bg = "rgba(15, 23, 42, 0.55)"
        card_border_top = "rgba(255, 255, 255, 0.28)"
        card_border_bot = "rgba(255, 255, 255, 0.10)"
        card_border = "rgba(255, 255, 255, 0.18)"
        sidebar_bg = "rgba(10, 14, 30, 0.62)"
        titlebar_bg = "rgba(8, 10, 24, 0.72)"
        input_bg = "rgba(0, 0, 0, 0.45)"
        input_border = "rgba(255, 255, 255, 0.25)"
        time_bg = "rgba(0, 0, 0, 0.40)"
        time_text = "#FFFFFF"
        time_border = "rgba(255, 255, 255, 0.30)"
        arrow_color = "#FFFFFF"
        combo_popup = "#16213E"
        nav_active = "rgba(56, 189, 248, 0.28)"
        nav_hover = "rgba(255, 255, 255, 0.10)"
        table_text = "#FFFFFF"
        header_sec = "rgba(255, 255, 255, 0.12)"
        header_text = "#FFFFFF"
        dialog_bg = "#16213E"
        grid_line = "rgba(255, 255, 255, 0.15)"
    else:
        # Pastel Frost Light Theme
        text_main = "#0F172A"
        text_sec = "#334155"
        card_bg = "rgba(255, 255, 255, 0.35)"
        card_border_top = "rgba(255, 255, 255, 0.90)"
        card_border_bot = "rgba(255, 255, 255, 0.20)"
        card_border = "rgba(255, 255, 255, 0.65)"
        sidebar_bg = "rgba(255, 255, 255, 0.45)"
        titlebar_bg = "rgba(255, 255, 255, 0.48)"
        input_bg = "#FFFFFF"
        input_border = "#CBD5E1"
        time_bg = "#FFFFFF"
        time_text = "#0F172A"
        time_border = "#CBD5E1"
        arrow_color = "#0F172A"
        combo_popup = "#FFFFFF"
        nav_active = "rgba(59, 130, 246, 0.16)"
        nav_hover = "rgba(255, 255, 255, 0.65)"
        table_text = "#0F172A"
        header_sec = "rgba(255, 255, 255, 0.50)"
        header_text = "#1E293B"
        dialog_bg = "#F1F5F9"
        grid_line = "rgba(148, 163, 184, 0.35)"

    return f"""
#RootCanvas {{
    background: transparent;
    border-radius: 14px;
}}

QDialog {{
    background: {dialog_bg};
}}

QMessageBox {{
    background-color: {dialog_bg};
}}

QMessageBox QLabel {{
    color: {text_main};
}}

QWidget {{
    font-family: "Segoe UI", sans-serif;
    font-size: 14px;
    color: {text_main};
}}

QLabel {{
    background: transparent;
    color: {text_main};
}}

QLabel#MutedLabel {{
    color: {text_sec};
    font-size: 13px;
}}

QLabel#HeaderTitle {{
    font-size: 24px;
    font-weight: bold;
    color: {text_main};
}}

QLabel#LogoLabel {{
    font-size: 22px;
    font-weight: bold;
    color: {text_main};
    letter-spacing: 1px;
}}

QLabel#StatNumber {{
    font-size: 26px;
    font-weight: bold;
    color: {text_main};
}}

QFrame#glassCard {{
    background-color: {card_bg};
    border-top: 2px solid {card_border_top};
    border-left: 2px solid {card_border_top};
    border-bottom: 1px solid {card_border_bot};
    border-right: 1px solid {card_border_bot};
    border-radius: 24px;
    padding: 15px;
}}

QFrame#glassCard QLabel {{
    color: {text_main};
}}

QFrame#Sidebar {{
    background-color: {sidebar_bg};
    border-right: 1px solid {card_border};
    border-bottom-left-radius: 14px;
}}

#CustomTitleBar {{
    background-color: {titlebar_bg};
    border-bottom: 1px solid {card_border};
    border-top-left-radius: 14px;
    border-top-right-radius: 14px;
}}

QPushButton#TitleMinBtn, QPushButton#TitleCloseBtn {{
    background-color: transparent;
    color: {text_main};
    border: none;
    border-radius: 6px;
    font-size: 13px;
    font-weight: bold;
    min-width: 34px;
    min-height: 26px;
}}

QPushButton#TitleMinBtn:hover {{
    background-color: rgba(148, 163, 184, 0.28);
}}

QPushButton#TitleCloseBtn:hover {{
    background-color: #EF4444;
    color: #FFFFFF;
}}

QLineEdit, QComboBox {{
    background-color: {input_bg};
    border: 1px solid {input_border};
    border-radius: 10px;
    padding: 8px 12px;
    color: {text_main};
    font-size: 14px;
}}

QLineEdit:focus, QComboBox:focus {{
    border: 1px solid #3B82F6;
}}

QTimeEdit, QSpinBox, QDateEdit {{
    background-color: {time_bg};
    color: {time_text};
    border: 1px solid {time_border};
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 28px;
    font-size: 14px;
}}

QTimeEdit::up-button, QSpinBox::up-button,
QTimeEdit::down-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    background-color: rgba(148, 163, 184, 0.18);
    border-left: 1px solid {time_border};
}}

QTimeEdit::up-button:hover, QSpinBox::up-button:hover,
QTimeEdit::down-button:hover, QSpinBox::down-button:hover {{
    background-color: rgba(59, 130, 246, 0.25);
}}

QTimeEdit::up-arrow, QSpinBox::up-arrow {{
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-bottom: 6px solid {arrow_color};
}}

QTimeEdit::down-arrow, QSpinBox::down-arrow {{
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {arrow_color};
}}

QComboBox::drop-down {{
    border: none;
    width: 28px;
}}

QComboBox QAbstractItemView {{
    background-color: {combo_popup};
    color: {text_main};
    border: 1px solid {input_border};
    selection-background-color: rgba(59, 130, 246, 0.22);
}}

QPushButton#GradientBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #60A5FA, stop:1 #3B82F6);
    color: #FFFFFF;
    border: 1px solid rgba(59, 130, 246, 0.50);
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: bold;
}}

QPushButton#GradientBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3B82F6, stop:1 #2563EB);
}}

QPushButton#GlassBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #F472B6, stop:1 #EC4899);
    color: #FFFFFF;
    border: 1px solid rgba(236, 72, 153, 0.45);
    border-radius: 12px;
    padding: 10px 18px;
    font-weight: bold;
}}

QPushButton#GlassBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #EC4899, stop:1 #DB2777);
}}

QPushButton#NavBtn {{
    background-color: transparent;
    color: {text_sec};
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 10px 14px;
    text-align: left;
    font-size: 14px;
}}

QPushButton#NavBtn:hover {{
    background-color: {nav_hover};
    color: {text_main};
}}

QPushButton#NavBtn[active="true"] {{
    background-color: {nav_active};
    border: 1px solid {card_border};
    color: {text_main};
    font-weight: bold;
}}

QPushButton#LogoutBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #F472B6, stop:1 #EC4899);
    color: #FFFFFF;
    border: 1px solid rgba(236, 72, 153, 0.45);
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: bold;
}}

QPushButton#LogoutBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #EC4899, stop:1 #DB2777);
}}

QTableWidget, QListWidget {{
    background-color: transparent;
    color: {table_text};
    font-size: 14px;
    font-weight: 500;
    border: 1px solid {card_border};
    border-radius: 12px;
    gridline-color: {grid_line};
    selection-background-color: rgba(59, 130, 246, 0.22);
}}

QHeaderView::section {{
    background-color: {header_sec};
    color: {header_text};
    font-weight: bold;
    border: none;
    padding: 6px;
}}

QTableWidget::item, QListWidget::item {{
    background-color: transparent;
    color: {table_text};
    font-size: 14px;
    font-weight: 500;
    padding: 6px;
}}

QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}

QCheckBox {{
    spacing: 10px;
    color: {text_main};
}}
"""


# ============================================================================
# Reusable Liquid Widgets: LiquidCanvas, LiquidButton, GlassCard, WaveChart
# ============================================================================
class LiquidCanvasWidget(QWidget):
    """Static cached QPixmap background with Pastel Frost gradient and pastel orbs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RootCanvas")
        self.mode = "Light Mode"
        self._cached_pixmap = None

        # (base_x, base_y, radius, light_rgba, dark_rgba)
        self.orbs = [
            (0.20, 0.25, 270, QColor(96, 165, 250, 51), QColor(56, 189, 248, 70)),
            (0.78, 0.22, 310, QColor(244, 114, 182, 51), QColor(139, 92, 246, 75)),
            (0.32, 0.78, 290, QColor(244, 114, 182, 51), QColor(236, 72, 153, 55)),
            (0.80, 0.75, 260, QColor(96, 165, 250, 51), QColor(14, 165, 233, 65)),
        ]

    def set_mode(self, mode: str):
        self.mode = mode
        self._cached_pixmap = None
        self.update()

    def resizeEvent(self, event):
        self._cached_pixmap = None
        super().resizeEvent(event)

    def _rebuild_pixmap(self):
        w, h = max(1, self.width()), max(1, self.height())
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        grad = QLinearGradient(QPointF(0, 0), QPointF(w, h))
        is_dark = self.mode == "Dark Mode"
        if is_dark:
            grad.setColorAt(0.0, QColor("#0B0C1A"))
            grad.setColorAt(0.5, QColor("#121629"))
            grad.setColorAt(1.0, QColor("#1B1F3B"))
        else:
            grad.setColorAt(0.0, QColor("#E8F0FE"))
            grad.setColorAt(1.0, QColor("#F3E8FD"))

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), 14, 14)
        painter.setClipPath(path)
        painter.fillPath(path, grad)

        for bx, by, r, light_c, dark_c in self.orbs:
            color = dark_c if is_dark else light_c
            cx, cy = w * bx, h * by
            rad_grad = QRadialGradient(QPointF(cx, cy), r)
            rad_grad.setColorAt(0.0, color)
            rad_grad.setColorAt(0.65, QColor(color.red(), color.green(), color.blue(), int(color.alpha() * 0.45)))
            rad_grad.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
            painter.setBrush(rad_grad)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), r, r)

        painter.end()
        self._cached_pixmap = pm

    def paintEvent(self, event):
        if self._cached_pixmap is None or self._cached_pixmap.size() != self.size():
            self._rebuild_pixmap()
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._cached_pixmap)


class LiquidButton(QPushButton):
    """Button with lightweight bouncy geometry hover animation (no heavy shadow)."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._base_geom = None
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)

    def enterEvent(self, event):
        if self._base_geom is None:
            self._base_geom = self.geometry()
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(self._base_geom.adjusted(-3, -3, 3, 3))
        self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._base_geom is not None:
            self._anim.stop()
            self._anim.setStartValue(self.geometry())
            self._anim.setEndValue(self._base_geom)
            self._anim.start()
        super().leaveEvent(event)

    def resizeEvent(self, event):
        if not self.underMouse():
            self._base_geom = None
        super().resizeEvent(event)


class GlassCard(QFrame):
    def __init__(self, parent=None, padding=15):
        super().__init__(parent)
        self.setObjectName("glassCard")

        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(15)
        self.shadow.setOffset(0, 4)
        self.shadow.setColor(QColor(15, 23, 42, 28))
        self.setGraphicsEffect(self.shadow)

        self.card_layout = QVBoxLayout(self)
        self.card_layout.setContentsMargins(padding, padding, padding, padding)
        self.card_layout.setSpacing(10)


class AttendanceRingWidget(QWidget):
    """Circular progress ring with rounded cap blue gradient arc (#3B82F6 -> #60A5FA)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(118, 118)
        self.rate = 0
        self.theme_mode = "Light Mode"

    def set_data(self, rate: int, mode: str):
        self.rate = max(0, min(100, int(rate)))
        self.theme_mode = mode
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        is_dark = self.theme_mode == "Dark Mode"
        rect = QRectF(12, 12, self.width() - 24, self.height() - 24)

        track_color = QColor(255, 255, 255, 45) if is_dark else QColor(148, 163, 184, 65)
        track_pen = QPen(track_color, 9)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(rect, 0, 360 * 16)

        if self.rate > 0:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0.0, QColor("#3B82F6"))
            grad.setColorAt(1.0, QColor("#60A5FA"))
            arc_pen = QPen(grad, 9)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            painter.drawArc(rect, 90 * 16, int(-self.rate * 360 / 100 * 16))

        painter.setPen(QColor("#FFFFFF") if is_dark else QColor("#0F172A"))
        painter.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        painter.drawText(
            QRectF(rect.left(), rect.center().y() - 20, rect.width(), 24),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.rate}%",
        )

        painter.setPen(QColor("#CBD5E1") if is_dark else QColor("#475569"))
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.drawText(
            QRectF(rect.left(), rect.center().y() + 4, rect.width(), 16),
            Qt.AlignmentFlag.AlignCenter,
            "Attendance Rate",
        )


class WeeklySummaryWidget(QWidget):
    """Modern Weekly Attendance summary card with real Mon-Sun data & progress ring."""

    TARGET_HOURS = 40.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        self.day_hours = [0.0] * 7
        self.theme_mode = "Light Mode"

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        # Top Row: Calendar icon + Title | "This Week ▾" pill
        top_row = QHBoxLayout()
        self.title_lbl = QLabel("📅  Weekly Attendance")
        self.title_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")
        top_row.addWidget(self.title_lbl)
        top_row.addStretch()

        self.week_pill = QLabel("This Week ▾")
        self.week_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(self.week_pill)
        root.addLayout(top_row)

        # Middle Section: Left Summary + Right Progress Ring & Target
        mid_row = QHBoxLayout()
        mid_row.setSpacing(16)

        left_col = QVBoxLayout()
        left_col.setSpacing(4)
        self.total_lbl = QLabel("0h 0m")
        self.total_lbl.setStyleSheet("font-size: 28px; font-weight: bold;")
        self.sub_lbl = QLabel("Hours Worked This Week")
        self.trend_lbl = QLabel("Start working to track progress")
        left_col.addWidget(self.total_lbl)
        left_col.addWidget(self.sub_lbl)
        left_col.addSpacing(4)
        left_col.addWidget(self.trend_lbl)
        left_col.addStretch()
        mid_row.addLayout(left_col, 1)

        right_box = QHBoxLayout()
        right_box.setSpacing(12)
        self.ring = AttendanceRingWidget()
        right_box.addWidget(self.ring)

        badge_col = QVBoxLayout()
        badge_col.setSpacing(6)
        badge_col.addStretch()
        self.status_badge = QLabel("In Progress")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.target_lbl = QLabel("Target: 40h")
        badge_col.addWidget(self.status_badge)
        badge_col.addWidget(self.target_lbl)
        badge_col.addStretch()
        right_box.addLayout(badge_col)
        mid_row.addLayout(right_box)
        root.addLayout(mid_row)

        # Bottom Row: 7 Mini Day Cards (Mon..Sun)
        days_row = QHBoxLayout()
        days_row.setSpacing(8)
        self.day_cards = []
        for day_name in self.days:
            card = QFrame()
            card_lay = QVBoxLayout(card)
            card_lay.setContentsMargins(6, 8, 6, 8)
            card_lay.setSpacing(4)

            d_lbl = QLabel(day_name)
            d_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            h_lbl = QLabel("0h 0m")
            h_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl = QLabel("–")
            icon_lbl.setFixedSize(22, 22)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

            card_lay.addWidget(d_lbl)
            card_lay.addWidget(h_lbl)
            card_lay.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignCenter)
            days_row.addWidget(card, 1)
            self.day_cards.append((card, d_lbl, h_lbl, icon_lbl))

        root.addLayout(days_row)
        self._refresh_ui()

    def set_theme_mode(self, mode: str):
        self.theme_mode = mode
        self._refresh_ui()

    def set_sessions(self, sessions: list):
        today = datetime.now().date()
        monday = today - timedelta(days=today.weekday())
        week_dates = [(monday + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        totals = [0.0] * 7
        for sess in sessions or []:
            if sess.get("type", "Work") != "Work":
                continue
            d_str = sess.get("date", "")
            if d_str in week_dates:
                totals[week_dates.index(d_str)] += float(sess.get("hours", 0.0))
        self.day_hours = totals
        self._refresh_ui()

    def start_animation(self):
        self._refresh_ui()

    def _refresh_ui(self):
        is_dark = self.theme_mode == "Dark Mode"
        text_main = "#FFFFFF" if is_dark else "#0F172A"
        text_sec = "#CBD5E1" if is_dark else "#475569"

        today_idx = datetime.now().weekday()
        weekly_total = sum(self.day_hours)
        rate = min(100, int(round((weekly_total / self.TARGET_HOURS) * 100)))

        self.title_lbl.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {text_main};")
        self.week_pill.setStyleSheet(
            f"background-color: {'rgba(255,255,255,0.14)' if is_dark else 'rgba(255,255,255,0.55)'}; "
            f"color: {text_sec}; border: 1px solid {'rgba(255,255,255,0.22)' if is_dark else 'rgba(255,255,255,0.85)'}; "
            "border-radius: 12px; padding: 4px 12px; font-size: 12px; font-weight: 600;"
        )

        self.total_lbl.setText(format_time(weekly_total))
        self.total_lbl.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {text_main};")
        self.sub_lbl.setStyleSheet(f"font-size: 13px; color: {text_sec};")

        if weekly_total > 0:
            self.trend_lbl.setText("↑ On Track")
            self.trend_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #16A34A;")
        else:
            self.trend_lbl.setText("Start working to track progress")
            self.trend_lbl.setStyleSheet(f"font-size: 12px; color: {text_sec};")

        self.ring.set_data(rate, self.theme_mode)

        if rate >= 50 or weekly_total > 0:
            self.status_badge.setText("✓ On Track!")
            self.status_badge.setStyleSheet(
                "background-color: rgba(22, 163, 74, 0.18); color: #16A34A; "
                "border: 1px solid rgba(22, 163, 74, 0.40); border-radius: 10px; "
                "padding: 4px 10px; font-size: 12px; font-weight: bold;"
            )
        else:
            self.status_badge.setText("In Progress")
            self.status_badge.setStyleSheet(
                f"background-color: {'rgba(255,255,255,0.12)' if is_dark else 'rgba(148,163,184,0.20)'}; "
                f"color: {text_sec}; border-radius: 10px; padding: 4px 10px; font-size: 12px; font-weight: 600;"
            )
        self.target_lbl.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {text_sec};")

        for idx, (card, d_lbl, h_lbl, icon_lbl) in enumerate(self.day_cards):
            hrs = self.day_hours[idx]
            is_today = idx == today_idx
            h_lbl.setText(format_time(hrs))

            if is_today:
                card_bg = "rgba(59, 130, 246, 0.22)" if is_dark else "rgba(219, 234, 254, 0.75)"
                card_border = "1.5px solid #3B82F6"
            else:
                card_bg = "rgba(255, 255, 255, 0.08)" if is_dark else "rgba(255, 255, 255, 0.45)"
                card_border = f"1px solid {'rgba(255,255,255,0.16)' if is_dark else 'rgba(255,255,255,0.75)'}"

            card.setStyleSheet(f"QFrame {{ background-color: {card_bg}; border: {card_border}; border-radius: 12px; }}")
            d_lbl.setStyleSheet(f"font-size: 12px; font-weight: bold; color: {text_main}; border: none; background: transparent;")
            h_lbl.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {text_sec}; border: none; background: transparent;")

            if idx <= today_idx and hrs > 0:
                icon_lbl.setText("✓")
                icon_lbl.setStyleSheet(
                    "background-color: #3B82F6; color: #FFFFFF; border-radius: 11px; "
                    "font-size: 11px; font-weight: bold; border: none;"
                )
            elif is_today and hrs == 0:
                icon_lbl.setText("")
                icon_lbl.setStyleSheet(
                    "background-color: #DBEAFE; border: 2px solid #3B82F6; border-radius: 11px;"
                )
            else:
                icon_lbl.setText("–")
                icon_lbl.setStyleSheet(
                    f"background-color: {'rgba(255,255,255,0.12)' if is_dark else 'rgba(148,163,184,0.28)'}; "
                    f"color: {text_sec}; border-radius: 11px; font-size: 12px; font-weight: bold; border: none;"
                )


class LiveClockWidget(QWidget):
    """Smooth 35ms rotating 3-pass glow arc live clock with time-of-day greeting."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(210, 190)
        self.pulse_angle = 0
        self.theme_mode = "Light Mode"

        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(35)
        self.clock_timer.timeout.connect(self._tick)
        self.clock_timer.start()

    def set_theme_mode(self, mode: str):
        self.theme_mode = mode
        self.update()

    def _tick(self):
        self.pulse_angle = (self.pulse_angle + 4) % 360
        self.update()

    def _get_greeting(self, hour: int) -> str:
        if 5 <= hour < 12:
            return "Good Morning! ☀️"
        if 12 <= hour < 17:
            return "Good Afternoon! 🌤️"
        if 17 <= hour < 21:
            return "Good Evening! 🌙"
        return "Good Night! ✨"

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        now = datetime.now()
        time_str = now.strftime("%I:%M:%S %p")
        greeting = self._get_greeting(now.hour)
        is_dark = self.theme_mode == "Dark Mode"

        size = min(self.width(), self.height()) - 18
        cx, cy = self.width() / 2.0, self.height() / 2.0
        rect = QRectF(cx - size / 2.0, cy - size / 2.0, size, size)

        # Base ring
        base_pen = QPen(QColor(255, 255, 255, 50) if is_dark else QColor(148, 163, 184, 70), 4)
        painter.setPen(base_pen)
        painter.drawEllipse(rect)

        # 3-pass rotating glow arc
        span = 110 * 16
        start = -self.pulse_angle * 16

        halo_pen = QPen(QColor(59, 130, 246, 60), 12)
        halo_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(halo_pen)
        painter.drawArc(rect, start, span)

        mid_pen = QPen(QColor(59, 130, 246, 140), 7)
        mid_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(mid_pen)
        painter.drawArc(rect, start, span)

        core_pen = QPen(QColor("#60A5FA") if is_dark else QColor("#3B82F6"), 4)
        core_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(core_pen)
        painter.drawArc(rect, start, span)

        # Greeting & Digital Time inside ring
        painter.setPen(QColor("#FFFFFF") if is_dark else QColor("#1E293B"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(
            QRectF(cx - size / 2.0, cy - 28, size, 24),
            Qt.AlignmentFlag.AlignCenter,
            greeting,
        )

        painter.setPen(QColor("#60A5FA") if is_dark else QColor("#3B82F6"))
        painter.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        painter.drawText(
            QRectF(cx - size / 2.0, cy + 2, size, 28),
            Qt.AlignmentFlag.AlignCenter,
            time_str,
        )


class CustomTitleBar(TitleBar):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("CustomTitleBar")
        self.setFixedHeight(36)
        self.minBtn.hide()
        self.maxBtn.hide()
        self.closeBtn.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 10, 0)

        lbl = QLabel("✦ ChronoTrack")
        lbl.setStyleSheet("font-size: 12px; font-weight: bold;")
        layout.addWidget(lbl)
        layout.addStretch()

        btn_min = QPushButton("—")
        btn_min.setObjectName("TitleMinBtn")
        btn_min.clicked.connect(parent.showMinimized)
        layout.addWidget(btn_min)

        btn_close = QPushButton("✕")
        btn_close.setObjectName("TitleCloseBtn")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton#TitleCloseBtn { background: transparent; color: #FFFFFF; border: none; border-radius: 6px; }"
            "QPushButton#TitleCloseBtn:hover { background-color: #EF4444; color: #FFFFFF; }"
        )
        btn_close.clicked.connect(parent.close)
        layout.addWidget(btn_close)


def create_glass_table(headers, rows):
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    for r, row_data in enumerate(rows):
        for c, val in enumerate(row_data):
            table.setItem(r, c, QTableWidgetItem(str(val)))
    return table


def filter_table(table: QTableWidget, query: str):
    q = query.strip().lower()
    for r in range(table.rowCount()):
        if not q:
            table.setRowHidden(r, False)
            continue
        match = any(
            table.item(r, c) is not None and q in table.item(r, c).text().lower()
            for c in range(table.columnCount())
        )
        table.setRowHidden(r, not match)


# ============================================================================
# RegisterDialog & LoginPage
# ============================================================================
class RegisterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("✦ Register New Account")
        self.setFixedWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)

        title = QLabel("Create Account")
        title.setObjectName("LogoLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        layout.addWidget(QLabel("Username"))
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Choose a unique username")
        layout.addWidget(self.user_input)

        layout.addWidget(QLabel("Password"))
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Enter password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_input)

        layout.addWidget(QLabel("Role"))
        self.role_combo = QComboBox()
        has_admin = any(u.get("role") == "Admin" for u in load_users_db())
        if has_admin:
            self.role_combo.addItems(["Employee"])
        else:
            self.role_combo.addItems(["Employee", "Admin"])
        layout.addWidget(self.role_combo)
        layout.addSpacing(8)

        save_btn = LiquidButton("Create Account")
        save_btn.setObjectName("GradientBtn")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._register_user)
        layout.addWidget(save_btn)

    def _register_user(self):
        username = self.user_input.text().strip()
        password = self.pass_input.text()
        role = self.role_combo.currentText()

        if not username or not password:
            QMessageBox.critical(self, "Registration Error", "Username and password cannot be empty.")
            return

        users = load_users_db()
        if role == "Admin" and any(u.get("role") == "Admin" for u in users):
            QMessageBox.critical(
                self,
                "Registration Locked",
                "An Admin account already exists. Only an existing Admin can create another Admin.",
            )
            return
        if any(u.get("username", "").lower() == username.lower() for u in users):
            QMessageBox.critical(
                self, "Registration Error", f"Username '{username}' already exists!"
            )
            return

        users.append({"username": username, "password": password, "role": role})
        save_users_db(users)
        QMessageBox.information(self, "Success", f"Account '{username}' ({role}) registered!")
        self.accept()


class CreateAdminDialog(QDialog):
    """Admin-only dialog to create a new Admin account."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("✦ Create New Admin")
        self.setFixedWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)

        title = QLabel("Create New Admin")
        title.setObjectName("LogoLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        layout.addWidget(QLabel("New Admin Username"))
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Enter new admin username")
        layout.addWidget(self.user_input)

        layout.addWidget(QLabel("Password"))
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Enter password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_input)
        layout.addSpacing(8)

        create_btn = LiquidButton("Create Admin")
        create_btn.setObjectName("GradientBtn")
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.clicked.connect(self._create_admin)
        layout.addWidget(create_btn)

    def _create_admin(self):
        username = self.user_input.text().strip()
        password = self.pass_input.text()
        if not username or not password:
            QMessageBox.critical(self, "Error", "Username and password cannot be empty.")
            return
        users = load_users_db()
        if any(u.get("username", "").lower() == username.lower() for u in users):
            QMessageBox.critical(self, "Error", f"Username '{username}' already exists!")
            return
        users.append({"username": username, "password": password, "role": "Admin"})
        save_users_db(users)
        QMessageBox.information(self, "Success", f"Admin account '{username}' created!")
        self.accept()


class LoginPage(QWidget):
    login_requested = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = GlassCard(padding=28)
        card.setFixedWidth(400)

        title = QLabel("✦ ChronoTrack")
        title.setObjectName("LogoLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.card_layout.addWidget(title)

        sub = QLabel("Smart Attendance Tracker")
        sub.setObjectName("MutedLabel")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.card_layout.addWidget(sub)
        card.card_layout.addSpacing(8)

        card.card_layout.addWidget(QLabel("Username"))
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Enter username")
        self.user_input.returnPressed.connect(self._on_login)
        card.card_layout.addWidget(self.user_input)

        card.card_layout.addWidget(QLabel("Password"))
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Enter password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.returnPressed.connect(self._on_login)
        card.card_layout.addWidget(self.pass_input)

        card.card_layout.addWidget(QLabel("Role"))
        self.role_combo = QComboBox()
        self.role_combo.addItems(["Employee", "Admin"])
        card.card_layout.addWidget(self.role_combo)
        card.card_layout.addSpacing(8)

        self.login_btn = LiquidButton("Login")
        self.login_btn.setObjectName("GradientBtn")
        self.login_btn.setDefault(True)
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.clicked.connect(self._on_login)
        card.card_layout.addWidget(self.login_btn)

        self.register_btn = LiquidButton("Register")
        self.register_btn.setObjectName("GlassBtn")
        self.register_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.register_btn.clicked.connect(self._open_register)
        card.card_layout.addWidget(self.register_btn)

        outer.addWidget(card)
        self.load_saved_config()

    def load_saved_config(self):
        if os.path.exists(USER_CONFIG_PATH):
            try:
                with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.user_input.setText(data.get("username", ""))
                idx = self.role_combo.findText(data.get("role", "Employee"))
                if idx >= 0:
                    self.role_combo.setCurrentIndex(idx)
            except (OSError, json.JSONDecodeError):
                pass
        else:
            self.user_input.clear()
            self.pass_input.clear()
            self.role_combo.setCurrentIndex(0)

    def _open_register(self):
        dlg = RegisterDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.user_input.setText(dlg.user_input.text().strip())
            self.pass_input.setText(dlg.pass_input.text())
            self.role_combo.setCurrentText(dlg.role_combo.currentText())

    def _on_login(self):
        username = self.user_input.text().strip()
        password = self.pass_input.text()

        users = load_users_db()
        matched = next(
            (u for u in users if u.get("username", "").lower() == username.lower()),
            None,
        )
        if matched is None:
            QMessageBox.critical(self, "Login Failed", "User does not exist. Please register first.")
            return
        if matched.get("password") != password:
            QMessageBox.critical(self, "Login Failed", "Incorrect password. Please try again.")
            return

        role = matched.get("role", self.role_combo.currentText())
        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"username": matched["username"], "role": role}, f, indent=2)
        self.login_requested.emit(matched["username"], role)


# ============================================================================
# OverviewPage (No Today's Sessions Table, Live Neon Clock, Bezier Graph)
# ============================================================================
class OverviewPage(QWidget):
    backend_sync_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_working = False
        self.current_username = "Elara Vance"

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        # Top Header
        header_row = QHBoxLayout()
        self.greeting_lbl = QLabel("Good morning, Elara!")
        self.greeting_lbl.setObjectName("HeaderTitle")
        header_row.addWidget(self.greeting_lbl)
        header_row.addStretch()

        self.punch_status_lbl = QLabel("Idle")
        self.punch_status_lbl.setStyleSheet("font-weight: bold; padding-right: 6px;")
        header_row.addWidget(self.punch_status_lbl)

        self.punch_btn = LiquidButton("Punch In")
        self.punch_btn.setObjectName("GradientBtn")
        self.punch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.punch_btn.clicked.connect(self._toggle_punch)
        header_row.addWidget(self.punch_btn)

        self.undo_btn = LiquidButton("Undo")
        self.undo_btn.setObjectName("GlassBtn")
        self.undo_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.undo_btn.clicked.connect(self._on_undo)
        header_row.addWidget(self.undo_btn)
        layout.addLayout(header_row)

        # Row 1: 4 Small Cards
        row1 = QHBoxLayout()
        row1.setSpacing(14)
        self.total_hours_val = self._make_stat_card(row1, "Total Hours", "0h 0m")
        self.overtime_val = self._make_stat_card(row1, "Overtime", "0h 0m")
        self.break_val = self._make_stat_card(row1, "Break Time", "0h 0m")
        self.late_val = self._make_stat_card(row1, "Late Arrivals", "0 Days")
        layout.addLayout(row1)

        # Row 2: Bezier Weekly Attendance Graph + Neon Live Clock
        row2 = QHBoxLayout()
        row2.setSpacing(14)

        left_card = GlassCard(padding=16)
        self.line_chart = WeeklySummaryWidget()
        left_card.card_layout.addWidget(self.line_chart)
        row2.addWidget(left_card, 3)

        right_card = GlassCard(padding=16)
        right_title = QLabel("Live Clock")
        right_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        right_card.card_layout.addWidget(right_title)
        self.live_clock = LiveClockWidget()
        right_card.card_layout.addWidget(self.live_clock, 1, Qt.AlignmentFlag.AlignCenter)
        row2.addWidget(right_card, 2)
        layout.addLayout(row2)

        # Row 3: Expanded Recent Notifications Card
        notif_card = GlassCard(padding=16)
        notif_title = QLabel("Recent Notifications")
        notif_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        notif_card.card_layout.addWidget(notif_title)
        self.notif_list_layout = QVBoxLayout()
        self.notif_list_layout.setSpacing(10)
        self.notif_empty_lbl = QLabel("No new notifications.")
        self.notif_empty_lbl.setStyleSheet("font-weight: 600; padding: 4px 2px;")
        self.notif_list_layout.addWidget(self.notif_empty_lbl)
        self.notif_list_layout.addStretch()
        notif_card.card_layout.addLayout(self.notif_list_layout)
        layout.addWidget(notif_card, 1)

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _make_stat_card(self, parent_layout, title_text, default_val):
        card = GlassCard(padding=15)
        lbl = QLabel(title_text)
        lbl.setObjectName("MutedLabel")
        val = QLabel(default_val)
        val.setObjectName("StatNumber")
        card.card_layout.addWidget(lbl)
        card.card_layout.addWidget(val)
        parent_layout.addWidget(card)
        return val

    def set_username(self, username: str):
        self.current_username = username
        first = username.split()[0] if username else "Elara"
        self.greeting_lbl.setText(f"Good morning, {first}!")
        self._clear_notifications()

    def start_animations(self):
        self.line_chart.start_animation()

    def _toggle_punch(self):
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.is_working:
            run_cpp_command(["punch_in", self.current_username, time_str])
            self.is_working = True
            self.punch_btn.setText("Punch Out")
            self.punch_status_lbl.setText("Working")
        else:
            run_cpp_command(["punch_out", self.current_username, time_str])
            self.is_working = False
            self.punch_btn.setText("Punch In")
            self.punch_status_lbl.setText("Idle")
        self.backend_sync_requested.emit()

    def _on_undo(self):
        run_cpp_command(["undo", self.current_username])
        self.backend_sync_requested.emit()

    def _clear_notifications(self):
        while self.notif_list_layout.count() > 0:
            item = self.notif_list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                if w is self.notif_empty_lbl:
                    w.show()
                else:
                    w.deleteLater()
        self.notif_list_layout.addWidget(self.notif_empty_lbl)
        self.notif_list_layout.addStretch()

    def apply_backend_data(self, user_data: dict):
        work_hrs = float(user_data.get("totalHours", 0.0))
        overtime_hrs = float(user_data.get("overtime", 0.0))
        break_hrs = float(user_data.get("breakHours", 0.0))
        late_cnt = int(user_data.get("lateArrivals", 0))

        self.total_hours_val.setText(format_time(work_hrs))
        self.overtime_val.setText(format_time(overtime_hrs))
        self.break_val.setText(format_time(break_hrs))
        self.late_val.setText(f"{late_cnt} Days")

        punched_in = bool(user_data.get("isPunchedIn", False))
        self.is_working = punched_in
        self.punch_btn.setText("Punch Out" if punched_in else "Punch In")
        self.punch_status_lbl.setText("Working" if punched_in else "Idle")

        # Strict user-scoped notifications (zero cross-user privacy leak, no raw floats)
        self._clear_notifications()
        sessions = user_data.get("sessions", [])
        self.line_chart.set_sessions(sessions)
        notifs = []
        for sess in sessions[-5:]:
            if sess.get("username", self.current_username) != self.current_username:
                continue
            d = sess.get("date", "")
            st = sess.get("startTime", "")
            et = sess.get("endTime", "")
            hrs = float(sess.get("hours", 0.0))
            ot = float(sess.get("overtime", 0.0))
            if et:
                notifs.append(
                    f"• {d} | {st} - {et} | Worked {format_time(hrs)} (OT: {format_time(ot)})"
                )
            else:
                notifs.append(f"• {d} | Punched in at {st} (Active)")

        if notifs:
            self.notif_empty_lbl.hide()
            for txt in reversed(notifs):
                n_lbl = QLabel(txt)
                n_lbl.setStyleSheet("font-weight: 600; padding: 4px 2px;")
                self.notif_list_layout.insertWidget(0, n_lbl)

    def filter_notifications(self, query: str) -> int:
        q = query.strip().lower()
        visible_count = 0
        for i in range(self.notif_list_layout.count()):
            w = self.notif_list_layout.itemAt(i).widget()
            if w is None or w is self.notif_empty_lbl:
                continue
            match = (not q) or (q in w.text().lower())
            w.setVisible(match)
            if match:
                visible_count += 1
        return visible_count


# ============================================================================
# Other Tabs (Analytics, Reports, Admin Panel, History, Messages, Settings)
# ============================================================================
class AnalyticsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Attendance Analytics")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        card = GlassCard(padding=18)
        card.card_layout.addWidget(QLabel("Session History"))
        self.table = create_glass_table(["Date", "Hours", "Status"], [])
        card.card_layout.addWidget(self.table)
        layout.addWidget(card)

    def apply_backend_data(self, user_data: dict):
        self.table.setRowCount(0)
        for sess in user_data.get("sessions", []):
            hrs = float(sess.get("hours", 0.0))
            mins = int(round(hrs * 60))
            hrs_str = f"{mins // 60}h {mins % 60}m"
            status = sess.get("type", "Work")
            if not sess.get("endTime"):
                status = "Working"
            r = self.table.rowCount()
            self.table.insertRow(r)
            for c, val in enumerate((sess.get("date", ""), hrs_str, status)):
                self.table.setItem(r, c, QTableWidgetItem(val))

    def apply_search(self, query: str):
        filter_table(self.table, query)


class ReportsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_username = "Elara Vance"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Reports")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        card = GlassCard(padding=18)
        gen_btn = LiquidButton("Generate Weekly Report")
        gen_btn.setObjectName("GradientBtn")
        gen_btn.setFixedWidth(230)
        gen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gen_btn.clicked.connect(self._on_generate_weekly_report)
        card.card_layout.addWidget(gen_btn)

        card.card_layout.addWidget(QLabel("Generated Reports (reports/ folder)"))
        self.reports_list = QListWidget()
        card.card_layout.addWidget(self.reports_list)
        layout.addWidget(card)
        self.refresh_reports_list()

    def set_username(self, username: str):
        self.current_username = username
        self.refresh_reports_list()

    def _safe_user_prefix(self) -> str:
        safe_user = "".join(c if c.isalnum() else "_" for c in self.current_username)
        return f"ChronoTrack_Weekly_Report_{safe_user}_"

    def refresh_reports_list(self):
        self.reports_list.clear()
        prefix = self._safe_user_prefix()
        if os.path.exists(REPORTS_DIR):
            pdfs = sorted(
                (
                    f
                    for f in os.listdir(REPORTS_DIR)
                    if f.lower().endswith(".pdf") and f.startswith(prefix)
                ),
                reverse=True,
            )
            self.reports_list.addItems(pdfs)

    def _on_generate_weekly_report(self):
        # Verify data.json has sessions for current_username before generating PDF
        all_data = {}
        if os.path.exists(DATA_JSON_PATH):
            try:
                with open(DATA_JSON_PATH, "r", encoding="utf-8") as f:
                    all_data = json.load(f)
            except (OSError, json.JSONDecodeError):
                all_data = {}

        target = self.current_username.strip()
        user_data = all_data.get(target)
        if user_data is None:
            user_data = next(
                (v for k, v in all_data.items() if k.strip().lower() == target.lower() and isinstance(v, dict)),
                {},
            )
        if not isinstance(user_data, dict) or not user_data.get("sessions"):
            QMessageBox.warning(
                self,
                "Reports Error",
                "No attendance data found in data.json for your account. Please Punch In/Out first.",
            )
            return

        ok, output = run_cpp_command(["get_weekly_data", target])
        weekly = {}
        if ok and output:
            try:
                weekly = json.loads(output)
            except json.JSONDecodeError:
                weekly = {}
        if not weekly.get("sessions"):
            weekly = {
                "username": target,
                "totalHours": user_data.get("totalHours", 0.0),
                "overtime": user_data.get("overtime", 0.0),
                "sessions": user_data.get("sessions", []),
            }

        os.makedirs(REPORTS_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_user = "".join(c if c.isalnum() else "_" for c in target)
        pdf_path = os.path.join(REPORTS_DIR, f"ChronoTrack_Weekly_Report_{safe_user}_{ts}.pdf")

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 18)
        pdf.cell(0, 12, "ChronoTrack Weekly Report", ln=True, align="C")
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, f"Employee: {weekly.get('username', target)}", ln=True)
        pdf.cell(
            0,
            8,
            f"Total Hours: {format_time(float(weekly.get('totalHours', 0.0)))}   |   "
            f"Overtime: {format_time(float(weekly.get('overtime', 0.0)))}",
            ln=True,
        )
        pdf.ln(6)

        # Table Header
        pdf.set_font("Helvetica", "B", 10)
        col_widths = (35, 32, 32, 30, 30, 30)
        headers = ("Date", "Punch In", "Punch Out", "Type", "Hours", "Overtime")
        for w_col, h_txt in zip(col_widths, headers):
            pdf.cell(w_col, 8, h_txt, border=1, align="C")
        pdf.ln()

        # Table Rows
        pdf.set_font("Helvetica", "", 10)
        sessions = weekly.get("sessions", [])
        for s in sessions:
            vals = (
                str(s.get("date", "")),
                str(s.get("startTime", "")),
                str(s.get("endTime", "") or "Active"),
                str(s.get("type", "Work")),
                format_time(float(s.get("hours", 0.0))),
                format_time(float(s.get("overtime", 0.0))),
            )
            for w_col, val in zip(col_widths, vals):
                pdf.cell(w_col, 8, val, border=1, align="C")
            pdf.ln()

        pdf.output(pdf_path)
        self.refresh_reports_list()
        QMessageBox.information(self, "Report Generated", f"PDF saved to:\n{pdf_path}")


class AdminPage(QWidget):
    backend_sync_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Admin Panel — Registered Employees")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        card = GlassCard(padding=18)
        self.table = create_glass_table(
            ["Username", "Total Hours", "Overtime", "Late Count"], []
        )
        card.card_layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        sort_btn = LiquidButton("Sort by Late")
        sort_btn.setObjectName("GradientBtn")
        sort_btn.setFixedWidth(180)
        sort_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        sort_btn.clicked.connect(self._sort_by_late)
        btn_row.addWidget(sort_btn)

        create_admin_btn = LiquidButton("Create New Admin")
        create_admin_btn.setObjectName("GlassBtn")
        create_admin_btn.setFixedWidth(200)
        create_admin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_admin_btn.clicked.connect(self._open_create_admin)
        btn_row.addWidget(create_admin_btn)
        btn_row.addStretch()

        card.card_layout.addLayout(btn_row)
        layout.addWidget(card)

        # Company Settings Card (Office Start/End & Break)
        cfg_card = GlassCard(padding=18)
        cfg_title = QLabel("Company Settings")
        cfg_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        cfg_card.card_layout.addWidget(cfg_title)

        cfg_row = QHBoxLayout()
        cfg_row.setSpacing(14)

        cfg_row.addWidget(QLabel("Office Start Time:"))
        self.start_time_edit = QTimeEdit(QTime(9, 0))
        self.start_time_edit.setDisplayFormat("hh:mm AP")
        cfg_row.addWidget(self.start_time_edit)

        cfg_row.addWidget(QLabel("Office End Time:"))
        self.end_time_edit = QTimeEdit(QTime(17, 0))
        self.end_time_edit.setDisplayFormat("hh:mm AP")
        cfg_row.addWidget(self.end_time_edit)

        cfg_row.addWidget(QLabel("Standard Break (Minutes):"))
        self.break_spin = QSpinBox()
        self.break_spin.setRange(0, 240)
        self.break_spin.setValue(60)
        cfg_row.addWidget(self.break_spin)

        save_cfg_btn = LiquidButton("Save Settings")
        save_cfg_btn.setObjectName("GradientBtn")
        save_cfg_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_cfg_btn.clicked.connect(self._save_company_settings)
        cfg_row.addWidget(save_cfg_btn)

        cfg_card.card_layout.addLayout(cfg_row)
        layout.addWidget(cfg_card)
        self._load_company_settings()

    def _load_company_settings(self):
        if os.path.exists(CONFIG_JSON_PATH):
            try:
                with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                t_start = QTime.fromString(cfg.get("office_start", "09:00"), "HH:mm")
                t_end = QTime.fromString(cfg.get("office_end", "17:00"), "HH:mm")
                if t_start.isValid():
                    self.start_time_edit.setTime(t_start)
                if t_end.isValid():
                    self.end_time_edit.setTime(t_end)
                self.break_spin.setValue(int(cfg.get("break_mins", 60)))
            except (OSError, json.JSONDecodeError, ValueError):
                pass

    def _save_company_settings(self):
        cfg = {
            "office_start": self.start_time_edit.time().toString("HH:mm"),
            "office_end": self.end_time_edit.time().toString("HH:mm"),
            "break_mins": int(self.break_spin.value()),
        }
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        QMessageBox.information(self, "Company Settings", "Saved company office hours & break settings!")

    def apply_backend_data(self, data: dict):
        self.table.setRowCount(0)
        seen = set()
        rows = []

        for u in load_users_db():
            uname = u.get("username", "")
            seen.add(uname)
            udata = data.get(uname, {})
            hrs = float(udata.get("totalHours", 0.0))
            ot = float(udata.get("overtime", 0.0))
            late = int(udata.get("lateArrivals", 0))
            rows.append((uname, format_time(hrs), format_time(ot), late))

        for uname, udata in data.items():
            if uname not in seen and isinstance(udata, dict):
                hrs = float(udata.get("totalHours", 0.0))
                ot = float(udata.get("overtime", 0.0))
                late = int(udata.get("lateArrivals", 0))
                rows.append((uname, format_time(hrs), format_time(ot), late))

        for uname, hrs_s, ot_s, late in rows:
            r = self.table.rowCount()
            self.table.insertRow(r)
            for c, val in enumerate((uname, hrs_s, ot_s, str(late))):
                self.table.setItem(r, c, QTableWidgetItem(val))

    def _open_create_admin(self):
        dlg = CreateAdminDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.backend_sync_requested.emit()

    def _sort_by_late(self):
        ok, output = run_cpp_command(["sort_late"])
        self.backend_sync_requested.emit()
        QMessageBox.information(
            self,
            "Admin Panel",
            output if (ok and output) else "Sorted employees by late arrivals.",
        )

    def apply_search(self, query: str):
        filter_table(self.table, query)


class HistoryPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_username = "Elara Vance"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        title = QLabel("History (BST Date Search)")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        # Search & Date Picker Bar
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter table...")
        self.search_input.textChanged.connect(self.apply_search)
        filter_row.addWidget(self.search_input, 2)

        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("yyyy-MM-dd")
        self.date_picker.setDate(QDate.currentDate())
        filter_row.addWidget(self.date_picker)

        search_btn = LiquidButton("Search")
        search_btn.setObjectName("GradientBtn")
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.clicked.connect(self._search_by_date)
        filter_row.addWidget(search_btn)

        layout.addLayout(filter_row)

        card = GlassCard(padding=18)
        self.table = create_glass_table(
            ["Date", "Punch In", "Punch Out", "Total Hours", "Overtime"], []
        )
        card.card_layout.addWidget(self.table)
        layout.addWidget(card)

    def set_username(self, username: str):
        self.current_username = username

    def _populate_sessions(self, sessions: list):
        self.table.setRowCount(0)
        for sess in sessions:
            hrs = float(sess.get("hours", 0.0))
            ot = float(sess.get("overtime", 0.0))
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = (
                sess.get("date", ""),
                sess.get("startTime", ""),
                sess.get("endTime", "") or "Active",
                format_time(hrs),
                format_time(ot),
            )
            for c, val in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(val))

    def _search_by_date(self):
        date_str = self.date_picker.date().toString("yyyy-MM-dd")
        ok, output = run_cpp_command(["search_date", date_str, self.current_username])
        if ok and output:
            try:
                results = json.loads(output)
                self._populate_sessions(results)
                return
            except json.JSONDecodeError:
                pass
        self._populate_sessions([])

    def apply_backend_data(self, user_data: dict):
        self._populate_sessions(user_data.get("sessions", []))

    def apply_search(self, query: str):
        filter_table(self.table, query)


class WorkflowGraphWidget(QWidget):
    """Visualizes the daily attendance lifecycle Graph (Nodes & Edges) with BFS highlight."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(260)
        self.nodes = ["Arrive", "Punch In", "Work", "Break", "Punch Out"]
        self.edges = [(0, 1), (1, 2), (2, 3), (3, 4)]
        self.bfs_order = [0, 1, 2, 3, 4]
        self.visited_count = 0
        self.theme_mode = "Light Mode"

        self.bfs_timer = QTimer(self)
        self.bfs_timer.setInterval(450)
        self.bfs_timer.timeout.connect(self._step_bfs)

    def set_theme_mode(self, mode: str):
        self.theme_mode = mode
        self.update()

    def start_bfs(self):
        self.visited_count = 0
        self.bfs_timer.start()

    def _step_bfs(self):
        if self.visited_count < len(self.bfs_order):
            self.visited_count += 1
            self.update()
        else:
            self.bfs_timer.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cy = h / 2.0
        positions = [
            QPointF(w * 0.12, cy),
            QPointF(w * 0.31, cy - 55),
            QPointF(w * 0.50, cy),
            QPointF(w * 0.69, cy + 55),
            QPointF(w * 0.88, cy),
        ]
        is_dark = self.theme_mode == "Dark Mode"

        # Solid elegant gray/blue edges
        painter.setPen(QPen(QColor("#64748B") if is_dark else QColor("#94A3B8"), 2.5))
        for u, v in self.edges:
            painter.drawLine(positions[u], positions[v])

        # Draw nodes
        visited_set = set(self.bfs_order[: self.visited_count])
        radius = 40
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        for idx, name in enumerate(self.nodes):
            pt = positions[idx]
            is_visited = idx in visited_set

            # Soft drop shadow
            painter.setBrush(QColor(0, 0, 0, 50) if is_dark else QColor(15, 23, 42, 24))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(pt.x(), pt.y() + 4), radius, radius)

            if is_visited:
                painter.setBrush(QColor("#14532D") if is_dark else QColor("#DCFCE7"))
                painter.setPen(QPen(QColor("#4ADE80") if is_dark else QColor("#16A34A"), 2.5))
            else:
                painter.setBrush(QColor("#1E293B") if is_dark else QColor("#FFFFFF"))
                painter.setPen(QPen(QColor("#60A5FA") if is_dark else QColor("#3B82F6"), 2.5))
            painter.drawEllipse(pt, radius, radius)

            if is_visited:
                painter.setPen(QColor("#DCFCE7") if is_dark else QColor("#166534"))
            else:
                painter.setPen(QColor("#E2E8F0") if is_dark else QColor("#1E3A8A"))
            painter.drawText(
                QRectF(pt.x() - radius, pt.y() - 14, radius * 2, 28),
                Qt.AlignmentFlag.AlignCenter,
                name,
            )


class WorkflowPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(12)

        title = QLabel("Employee Attendance Workflow (Graph & BFS)")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        subtitle = QLabel("Graph Data Structure (BFS Traversal) modeling the daily attendance lifecycle.")
        subtitle.setObjectName("MutedLabel")
        layout.addWidget(subtitle)

        card = GlassCard(padding=20)
        self.graph_widget = WorkflowGraphWidget()
        card.card_layout.addWidget(self.graph_widget)

        btn_row = QHBoxLayout()
        bfs_btn = LiquidButton("Run BFS")
        bfs_btn.setObjectName("GradientBtn")
        bfs_btn.setFixedWidth(160)
        bfs_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        bfs_btn.clicked.connect(self._on_run_bfs)
        btn_row.addWidget(bfs_btn)

        self.bfs_lbl = QLabel("Click 'Run BFS' to traverse the attendance lifecycle graph.")
        self.bfs_lbl.setObjectName("MutedLabel")
        btn_row.addWidget(self.bfs_lbl)
        btn_row.addStretch()

        card.card_layout.addLayout(btn_row)
        layout.addWidget(card)
        layout.addStretch()

    def _on_run_bfs(self):
        self.graph_widget.start_bfs()
        self.bfs_lbl.setText("BFS Order: Arrive -> Punch In -> Work -> Break -> Punch Out")


class SettingsPage(QWidget):
    theme_changed = pyqtSignal(str)
    acrylic_toggled = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("HeaderTitle")
        layout.addWidget(title)

        card = GlassCard(padding=20)
        card.card_layout.addWidget(QLabel("Appearance Mode"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light Mode", "Dark Mode"])
        self.theme_combo.currentTextChanged.connect(self.theme_changed.emit)
        card.card_layout.addWidget(self.theme_combo)

        self.acrylic_cb = QCheckBox("Enable Acrylic Blur")
        self.acrylic_cb.setChecked(False)
        self.acrylic_cb.toggled.connect(self.acrylic_toggled.emit)
        card.card_layout.addWidget(self.acrylic_cb)

        self.notif_pref_cb = QCheckBox("Notification Preferences")
        self.notif_pref_cb.setChecked(True)
        card.card_layout.addWidget(self.notif_pref_cb)

        layout.addWidget(card)
        layout.addStretch()


# ============================================================================
# MainAppPage (240px Sidebar + Right QStackedWidget)
# ============================================================================
class MainAppPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_role = "Employee"
        self._latest_all_data = {}
        self._latest_user_data = {}
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(16, 20, 16, 18)
        sb.setSpacing(6)

        logo = QLabel("✦ ChronoTrack")
        logo.setObjectName("LogoLabel")
        sb.addWidget(logo)
        sb.addSpacing(14)

        self.nav_buttons = []
        nav_items = [
            ("◈  Overview", 0),
            ("▤  Analytics", 1),
            ("◫  Reports", 2),
            ("⛨  Admin Panel", 3),
            ("▦  History", 4),
            ("◌  Workflow", 5),
            ("⚙  Settings", 6),
        ]
        for label, idx in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("NavBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._switch_tab(i))
            sb.addWidget(btn)
            self.nav_buttons.append(btn)

        self.admin_btn = self.nav_buttons[3]
        self.admin_btn.setVisible(False)
        sb.addStretch()

        profile = GlassCard(padding=12)
        self.profile_name = QLabel("Elara Vance")
        self.profile_name.setStyleSheet("font-weight: bold;")
        self.profile_role = QLabel("Employee")
        self.profile_role.setObjectName("MutedLabel")
        profile.card_layout.setSpacing(4)
        profile.card_layout.addWidget(self.profile_name)
        profile.card_layout.addWidget(self.profile_role)

        logout_btn = QPushButton("Logout")
        logout_btn.setObjectName("LogoutBtn")
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.clicked.connect(self.logout_requested.emit)
        profile.card_layout.addWidget(logout_btn)
        sb.addWidget(profile)

        # Right Content Wrapper (Global Search Header + QStackedWidget)
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        global_header = QFrame()
        gh_layout = QHBoxLayout(global_header)
        gh_layout.setContentsMargins(24, 14, 24, 4)
        gh_layout.setSpacing(8)

        self.search_feedback_lbl = QLabel("")
        self.search_feedback_lbl.setObjectName("MutedLabel")
        gh_layout.addWidget(self.search_feedback_lbl)
        gh_layout.addStretch()

        self.global_search_bar = QLineEdit()
        self.global_search_bar.setPlaceholderText("Search date, sessions, or employees...")
        self.global_search_bar.setFixedWidth(300)
        self.global_search_bar.textChanged.connect(self.filter_current_tab)
        self.global_search_bar.returnPressed.connect(self.handle_search_enter)
        gh_layout.addWidget(self.global_search_bar)

        self.clear_search_btn = QPushButton("✕")
        self.clear_search_btn.setObjectName("TitleMinBtn")
        self.clear_search_btn.setFixedSize(34, 34)
        self.clear_search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_search_btn.clicked.connect(self.clear_search)
        gh_layout.addWidget(self.clear_search_btn)

        right_layout.addWidget(global_header)

        self.overview_page = OverviewPage()
        self.analytics_page = AnalyticsPage()
        self.reports_page = ReportsPage()
        self.admin_page = AdminPage()
        self.history_page = HistoryPage()
        self.workflow_page = WorkflowPage()
        self.settings_page = SettingsPage()

        self.content_stack = QStackedWidget()
        for page in (
            self.overview_page,
            self.analytics_page,
            self.reports_page,
            self.admin_page,
            self.history_page,
            self.workflow_page,
            self.settings_page,
        ):
            self.content_stack.addWidget(page)

        right_layout.addWidget(self.content_stack, 1)

        self.overview_page.backend_sync_requested.connect(self.load_data)
        self.admin_page.backend_sync_requested.connect(self.load_data)
        self.content_stack.currentChanged.connect(self._on_tab_changed)

        root.addWidget(sidebar)
        root.addWidget(right_container, 1)
        self._switch_tab(0)
        self.load_data()

    def _on_tab_changed(self, _index: int):
        self.load_data()
        self.reports_page.refresh_reports_list()
        self.filter_current_tab(self.global_search_bar.text())

    def load_data(self):
        data = {}
        if os.path.exists(DATA_JSON_PATH):
            try:
                with open(DATA_JSON_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, json.JSONDecodeError):
                data = {}
        target = self.overview_page.current_username.strip()
        user_data = data.get(target)
        if user_data is None:
            user_data = next(
                (v for k, v in data.items() if k.strip().lower() == target.lower() and isinstance(v, dict)),
                {},
            )
        if not isinstance(user_data, dict):
            user_data = {}
        self._latest_all_data = data
        self._latest_user_data = user_data
        print("LOADED DATA:", user_data)
        idx = self.content_stack.currentIndex()
        if idx == 0:
            self.overview_page.apply_backend_data(user_data)
        elif idx == 1:
            self.analytics_page.apply_backend_data(user_data)
        elif idx == 2:
            self.reports_page.refresh_reports_list()
        elif idx == 3:
            if self.current_role == "Admin":
                self.admin_page.apply_backend_data(data)
            else:
                self.admin_page.table.setRowCount(0)
        elif idx == 4:
            self.history_page.apply_backend_data(user_data)

    def clear_all_user_data(self):
        self._latest_all_data = {}
        self._latest_user_data = {}
        self.global_search_bar.clear()
        self.search_feedback_lbl.setText("")
        self.overview_page._clear_notifications()
        self.analytics_page.table.setRowCount(0)
        self.history_page.table.setRowCount(0)
        self.reports_page.reports_list.clear()
        self.admin_page.table.setRowCount(0)

    def configure_user(self, username: str, role: str):
        self.current_role = role
        self.profile_name.setText(username)
        self.profile_role.setText(role)
        self.overview_page.set_username(username)
        self.reports_page.set_username(username)
        self.history_page.set_username(username)
        self.admin_btn.setVisible(role == "Admin")
        self.global_search_bar.clear()
        self.search_feedback_lbl.setText("")
        self.load_data()
        self._switch_tab(0)
        self.overview_page.start_animations()

    def _switch_tab(self, index: int):
        if index == 3 and self.current_role != "Admin":
            return
        self.content_stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.filter_current_tab(self.global_search_bar.text())

    def clear_search(self):
        self.global_search_bar.clear()
        self.search_feedback_lbl.setText("")
        self.filter_current_tab("")

    def _filter_table_rows(self, table: QTableWidget, query: str) -> int:
        q = query.strip().lower()
        visible = 0
        for row in range(table.rowCount()):
            if not q:
                table.setRowHidden(row, False)
                visible += 1
                continue
            match = any(
                table.item(row, col) is not None and q in table.item(row, col).text().lower()
                for col in range(table.columnCount())
            )
            table.setRowHidden(row, not match)
            if match:
                visible += 1
        return visible

    def filter_current_tab(self, text: str):
        self.search_feedback_lbl.setText("")
        current_page = self.content_stack.currentWidget()
        if isinstance(current_page, (AnalyticsPage, HistoryPage, AdminPage)):
            self._filter_table_rows(current_page.table, text)
        elif current_page is self.overview_page:
            self.overview_page.filter_notifications(text)
        elif current_page is self.reports_page:
            q = text.strip().lower()
            for i in range(self.reports_page.reports_list.count()):
                item = self.reports_page.reports_list.item(i)
                item.setHidden(bool(q) and q not in item.text().lower())

    def handle_search_enter(self):
        query = self.global_search_bar.text().strip()
        if not query:
            self.search_feedback_lbl.setText("")
            return
        q_low = query.lower()
        current_page = self.content_stack.currentWidget()

        if isinstance(current_page, (AnalyticsPage, HistoryPage, AdminPage)):
            vis = self._filter_table_rows(current_page.table, query)
            if vis == 0:
                msg = f"No matching records found for '{query}'."
                self.search_feedback_lbl.setText(msg)
                QMessageBox.information(self, "Search", msg)
            else:
                self.search_feedback_lbl.setText(f"Found {vis} matching record(s).")
            return

        if current_page is self.overview_page:
            # 1. Admin searching an employee username -> switch to Admin Panel
            all_names = {u.get("username", "").lower() for u in load_users_db()} | {
                k.lower() for k in self._latest_all_data.keys()
            }
            if self.current_role == "Admin" and any(q_low in n for n in all_names if n):
                self._switch_tab(3)
                vis = self._filter_table_rows(self.admin_page.table, query)
                self.search_feedback_lbl.setText(f"Found {vis} matching employee(s).")
                return

            # 2. Check current user's own sessions -> switch to HistoryPage
            user_sessions = self._latest_user_data.get("sessions", [])
            matching_sess = [
                s for s in user_sessions
                if any(
                    q_low in str(s.get(k, "")).lower()
                    for k in ("date", "startTime", "endTime", "type")
                )
            ]
            if matching_sess:
                self._switch_tab(4)
                parsed_date = QDate.fromString(query, "yyyy-MM-dd")
                if parsed_date.isValid():
                    self.history_page.date_picker.setDate(parsed_date)
                vis = self._filter_table_rows(self.history_page.table, query)
                self.search_feedback_lbl.setText(f"Found {vis} matching session(s).")
                return

            # 3. Employee searching another user's username -> strict privacy block
            own_lower = self.overview_page.current_username.strip().lower()
            if self.current_role != "Admin" and any(
                q_low == n and n != own_lower for n in all_names if n
            ):
                msg = "No matching records found in your account."
                self.search_feedback_lbl.setText(msg)
                QMessageBox.information(self, "Search", msg)
                return

            # 4. Otherwise check visible notifications on OverviewPage
            vis_notifs = self.overview_page.filter_notifications(query)
            if vis_notifs == 0:
                msg = f"No matching records found for '{query}'."
                self.search_feedback_lbl.setText(msg)
                QMessageBox.information(self, "Search", msg)
            else:
                self.search_feedback_lbl.setText(f"Found {vis_notifs} matching notification(s).")
            return

        if current_page is self.reports_page:
            vis_rep = 0
            for i in range(self.reports_page.reports_list.count()):
                item = self.reports_page.reports_list.item(i)
                m = q_low in item.text().lower()
                item.setHidden(not m)
                if m:
                    vis_rep += 1
            if vis_rep == 0:
                msg = f"No matching records found for '{query}'."
                self.search_feedback_lbl.setText(msg)
                QMessageBox.information(self, "Search", msg)
            else:
                self.search_feedback_lbl.setText(f"Found {vis_rep} matching report(s).")
            return

        msg = f"No matching records found for '{query}'."
        self.search_feedback_lbl.setText(msg)
        QMessageBox.information(self, "Search", msg)


# ============================================================================
# Frameless Main Window
# ============================================================================
class ChronoTrackWindow(FramelessWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ChronoTrack - Employee Attendance Tracker")
        self.setMinimumSize(1024, 680)

        self.setTitleBar(CustomTitleBar(self))

        self.root_canvas = LiquidCanvasWidget(self)
        canvas_layout = QVBoxLayout(self.root_canvas)
        canvas_layout.setContentsMargins(0, self.titleBar.height(), 0, 0)
        canvas_layout.setSpacing(0)

        self.main_stack = QStackedWidget()
        self.login_page = LoginPage()
        self.main_app_page = MainAppPage()

        self.main_stack.addWidget(self.login_page)
        self.main_stack.addWidget(self.main_app_page)
        canvas_layout.addWidget(self.main_stack)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.root_canvas)

        self.login_page.login_requested.connect(self._handle_login)
        self.main_app_page.logout_requested.connect(self._handle_logout)
        self.main_app_page.settings_page.theme_changed.connect(self.apply_theme)
        self.main_app_page.settings_page.acrylic_toggled.connect(self._toggle_acrylic)

        self.titleBar.raise_()
        self.apply_theme("Light Mode")

    def apply_theme(self, mode: str):
        self.root_canvas.set_mode(mode)
        self.main_app_page.overview_page.line_chart.set_theme_mode(mode)
        self.main_app_page.overview_page.live_clock.set_theme_mode(mode)
        self.main_app_page.workflow_page.graph_widget.set_theme_mode(mode)
        self.setStyleSheet(build_qss(mode))

    def _toggle_acrylic(self, enabled: bool):
        if enabled:
            self.windowEffect.setAcrylicEffect(self.winId(), gradientColor="337F7FD5", enableShadow=True)
        else:
            self.windowEffect.removeBackgroundEffect(self.winId())

    def _handle_login(self, username: str, role: str):
        self.main_app_page.configure_user(username, role)
        self.main_stack.setCurrentIndex(1)

    def _handle_logout(self):
        if os.path.exists(USER_CONFIG_PATH):
            try:
                os.remove(USER_CONFIG_PATH)
            except OSError:
                pass
        self.main_app_page.clear_all_user_data()
        self.login_page.load_saved_config()
        self.main_stack.setCurrentIndex(0)

    def closeEvent(self, event):
        QApplication.instance().quit()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 14))
    win = ChronoTrackWindow()
    win.showMaximized()
    sys.exit(app.exec())
