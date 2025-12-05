import sys
import ctypes
import threading
import keyboard
from PyQt5 import QtCore, QtWidgets, QtGui
from PyQt5.QtCore import Qt
from PyQt5.QtWebEngineWidgets import QWebEngineView

# ---------- Configurações ----------
CHANNEL = "sarahmiller00"
CHAT_URL = f"https://www.twitch.tv/popout/{CHANNEL}/chat"
WINDOW_WIDTH = 360
WINDOW_HEIGHT = 600
INITIAL_OPACITY = 0.40
CLICK_THROUGH_ON_START = True
# -----------------------------------

# Win32 constants
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020

user32 = ctypes.windll.user32
SetWindowLong = user32.SetWindowLongW
GetWindowLong = user32.GetWindowLongW


class ChatOverlay(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setWindowOpacity(INITIAL_OPACITY)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

        # Estado atual
        self.click_through = CLICK_THROUGH_ON_START
        self.drag_enabled = False

        # Layout e web view
        layout = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = QWebEngineView()
        self.web.setUrl(QtCore.QUrl(CHAT_URL))
        layout.addWidget(self.web)
        self.setLayout(layout)

        # Posiciona no canto direito da tela
        QtCore.QTimer.singleShot(300, self.position_and_apply)

        # Atalhos locais (caso a janela esteja em foco)
        toggle_shortcut = QtWidgets.QShortcut(QtGui.QKeySequence("F8"), self)
        toggle_shortcut.activated.connect(self.toggle_click_through)
        quit_shortcut = QtWidgets.QShortcut(QtGui.QKeySequence("F9"), self)
        quit_shortcut.activated.connect(QtWidgets.qApp.quit)

        # Atalhos globais (Alt+T → alternar modo arrastar)
        keyboard.add_hotkey("alt+t", self.toggle_drag)
        keyboard.add_hotkey("alt+q", QtWidgets.qApp.quit)
    
    def toggle_drag(self):
        """Alterna entre modo arrastar e modo bloqueado"""
        self.drag_enabled = not getattr(self, "drag_enabled", False)

        hwnd = int(self.winId())
        ex = GetWindowLong(hwnd, GWL_EXSTYLE)

        if self.drag_enabled:
            # Desativa click-through pra permitir cliques e arrastar
            ex &= ~WS_EX_TRANSPARENT
            SetWindowLong(hwnd, GWL_EXSTYLE, ex)
            self.click_through = False
            print("🔓 Modo arrastar ativado (Alt+T novamente para travar).")
        else:
            # Reativa o click-through
            ex |= WS_EX_TRANSPARENT
            SetWindowLong(hwnd, GWL_EXSTYLE, ex)
            self.click_through = True
            print("🔒 Modo arrastar bloqueado.")

    def position_and_apply(self):
        """Posiciona no canto direito, centralizado verticalmente"""
        screen = QtWidgets.QApplication.primaryScreen().availableGeometry()
        x = screen.width() - self.width() - 20  # 20px de margem
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
        self.apply_win32_styles()

    def apply_win32_styles(self):
        hwnd = int(self.winId())
        ex = GetWindowLong(hwnd, GWL_EXSTYLE)
        ex |= WS_EX_LAYERED
        if self.click_through:
            ex |= WS_EX_TRANSPARENT
        SetWindowLong(hwnd, GWL_EXSTYLE, ex)

    def toggle_click_through(self):
        hwnd = int(self.winId())
        ex = GetWindowLong(hwnd, GWL_EXSTYLE)
        if ex & WS_EX_TRANSPARENT:
            ex &= ~WS_EX_TRANSPARENT
            self.click_through = False
            print("🟢 Click-through desativado (janela interativa).")
        else:
            ex |= WS_EX_TRANSPARENT
            self.click_through = True
            print("🔵 Click-through ativado (janela bloqueada).")
        SetWindowLong(hwnd, GWL_EXSTYLE, ex)

    def mousePressEvent(self, event):
        if self.drag_enabled and event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_enabled and hasattr(self, "_drag_pos"):
            self.move(event.globalPos() - self._drag_pos)
            event.accept()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    overlay = ChatOverlay()
    overlay.show()
    sys.exit(app.exec_())
