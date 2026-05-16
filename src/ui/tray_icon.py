from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QRadialGradient, QFont
from PySide6.QtCore import QTimer, Qt, QSize, Signal
from src.core.engine import Phase
import math


# 默认颜色方案
DEFAULT_COLORS = {
    'idle': QColor(80, 160, 255),
    'contract': QColor(255, 80, 60),
    'relax': QColor(80, 200, 160),
}


class AnimatedTrayIcon(QSystemTrayIcon):
    """系统托盘图标 + 动画效果"""

    FRAME_INTERVAL = 100  # ms

    # 信号
    start_clicked = Signal()
    stop_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = Phase.IDLE
        self._progress = 0.0
        self._current_rep = 0
        self._total_reps = 10
        self._idle_frame = 0.0
        self._contract_duration = 5.0
        self._is_running = False

        # 颜色（可自定义）
        self._color_idle = QColor(DEFAULT_COLORS['idle'])
        self._color_contract = QColor(DEFAULT_COLORS['contract'])
        self._color_relax = QColor(DEFAULT_COLORS['relax'])

        # 动画计时器
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(self.FRAME_INTERVAL)
        self._anim_timer.timeout.connect(self._update_frame)

        # 初始图标
        self._update_icon_idle()
        self.setToolTip('运动助手 - 等待开始')

        # 右键菜单
        self._menu = QMenu()
        self._action_show = self._menu.addAction('显示主窗口')
        self._menu.addSeparator()
        self._action_start = self._menu.addAction('▶ 开始')
        self._action_stop = self._menu.addAction('⏹ 停止')
        self._action_stop.setEnabled(False)
        self._menu.addSeparator()
        self._action_settings = self._menu.addAction('⚙ 设置')
        self._menu.addSeparator()
        self._action_quit = self._menu.addAction('退出')
        self.setContextMenu(self._menu)

        # 连接菜单信号
        self._action_start.triggered.connect(self.start_clicked)
        self._action_stop.triggered.connect(self.stop_clicked)
        self._action_settings.triggered.connect(self.settings_clicked)

        self._anim_timer.start()

    @property
    def action_show(self):
        return self._action_show

    @property
    def action_quit(self):
        return self._action_quit

    def set_running_state(self, is_running):
        """设置运行状态，更新菜单可用性"""
        self._is_running = is_running
        self._action_start.setEnabled(not is_running)
        self._action_stop.setEnabled(is_running)

    def set_colors(self, idle_color, contract_color, relax_color):
        """设置动画颜色"""
        self._color_idle = QColor(idle_color)
        self._color_contract = QColor(contract_color)
        self._color_relax = QColor(relax_color)

    def set_contract_duration(self, duration):
        self._contract_duration = duration

    def update_state(self, phase, progress, current_rep, total_reps):
        """由引擎驱动更新状态"""
        self._phase = phase
        self._progress = progress
        self._current_rep = current_rep
        self._total_reps = total_reps

        # 更新 tooltip
        if phase == Phase.CONTRACTING:
            remaining = max(0, (1.0 - progress) * self._contract_duration)
            self.setToolTip(f'🔴 收缩中 {current_rep}/{total_reps} | {remaining:.1f}s')
        elif phase == Phase.RELAXING:
            remaining = max(0, (1.0 - progress) * self._contract_duration)
            self.setToolTip(f'🟢 放松中 {current_rep}/{total_reps} | {remaining:.1f}s')
        else:
            self.setToolTip('运动助手 - 等待开始')

    def _update_frame(self):
        """每帧更新图标"""
        if self._phase == Phase.IDLE:
            self._idle_frame += 0.1
            self._update_icon_idle()
        elif self._phase == Phase.CONTRACTING:
            self._update_icon_contract(self._progress)
        elif self._phase == Phase.RELAXING:
            self._update_icon_relax(self._progress)

    def _update_icon_idle(self):
        """空闲状态：微弱呼吸脉冲"""
        size = 32
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        center = size / 2
        pulse = 0.5 + 0.15 * math.sin(self._idle_frame * 0.8)
        radius = 6 + pulse * 4

        c = self._color_idle
        gradient = QRadialGradient(center, center, radius * 1.5)
        gradient.setColorAt(0, QColor(c.red(), c.green(), c.blue(), 220))
        gradient.setColorAt(0.6, QColor(c.red(), c.green(), c.blue(), 160))
        gradient.setColorAt(1, QColor(c.red(), c.green(), c.blue(), 0))

        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(
            int(center - radius), int(center - radius),
            int(radius * 2), int(radius * 2)
        )
        painter.end()

        self.setIcon(QIcon(pixmap))

    def _interpolate_color(self, c1: QColor, c2: QColor, t: float) -> QColor:
        """线性插值两个颜色"""
        r = int(c1.red() + (c2.red() - c1.red()) * t)
        g = int(c1.green() + (c2.green() - c1.green()) * t)
        b = int(c1.blue() + (c2.blue() - c1.blue()) * t)
        return QColor(r, g, b)

    def _update_icon_contract(self, progress):
        """收缩状态：圆点扩张，颜色空闲→收缩"""
        size = 32
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        center = size / 2
        min_r, max_r = 4, 13
        radius = min_r + progress * (max_r - min_r)

        color = self._interpolate_color(self._color_idle, self._color_contract, progress)

        gradient = QRadialGradient(center, center, radius * 1.3)
        gradient.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 240))
        gradient.setColorAt(0.7, QColor(color.red(), color.green(), color.blue(), 180))
        gradient.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))

        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(
            int(center - radius), int(center - radius),
            int(radius * 2), int(radius * 2)
        )

        # 内圈"收紧"效果
        inner_r = radius * 0.4
        cc = self._color_contract
        painter.setBrush(QColor(cc.red(), cc.green(), cc.blue(), int(100 + progress * 100)))
        painter.drawEllipse(
            int(center - inner_r), int(center - inner_r),
            int(inner_r * 2), int(inner_r * 2)
        )

        painter.end()
        self.setIcon(QIcon(pixmap))

    def _update_icon_relax(self, progress):
        """放松状态：圆点收缩，颜色收缩→放松"""
        size = 32
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        center = size / 2
        min_r, max_r = 4, 13
        radius = max_r - progress * (max_r - min_r)

        color = self._interpolate_color(self._color_contract, self._color_relax, progress)

        gradient = QRadialGradient(center, center, radius * 1.3)
        gradient.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 240))
        gradient.setColorAt(0.7, QColor(color.red(), color.green(), color.blue(), 180))
        gradient.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))

        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(
            int(center - radius), int(center - radius),
            int(radius * 2), int(radius * 2)
        )

        # 内圈"放松"效果
        inner_r = radius * 0.4
        rc = self._color_relax
        painter.setBrush(QColor(rc.red(), rc.green(), rc.blue(), int(200 - progress * 150)))
        painter.drawEllipse(
            int(center - inner_r), int(center - inner_r),
            int(inner_r * 2), int(inner_r * 2)
        )

        painter.end()
        self.setIcon(QIcon(pixmap))

    def stop_animation(self):
        self._anim_timer.stop()
