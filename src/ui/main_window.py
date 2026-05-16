from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QProgressBar, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, Property, QPropertyAnimation, QEasingCurve, QSize, Signal
from PySide6.QtGui import QPainter, QColor, QRadialGradient, QConicalGradient, QPen, QFont
from src.core.engine import Phase, ExerciseEngine
from src.ui.tray_icon import AnimatedTrayIcon, DEFAULT_COLORS
import math


class BreathingWidget(QWidget):
    """中央呼吸圆环动画控件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(280, 280)
        self._scale = 0.6
        self._progress = 0.0
        self._phase = Phase.IDLE
        self._current_rep = 0
        self._total_reps = 10
        self._phase_time = 0.0
        self._contract_duration = 5.0
        self._relax_duration = 5.0

        # 颜色
        self._color_idle = QColor(DEFAULT_COLORS['idle'])
        self._color_contract = QColor(DEFAULT_COLORS['contract'])
        self._color_relax = QColor(DEFAULT_COLORS['relax'])

        # 缩放动画
        self._anim = QPropertyAnimation(self, b'scale')
        self._anim.setDuration(500)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutSine)

    def get_scale(self):
        return self._scale

    def set_scale(self, val):
        self._scale = val
        self.update()

    scale = Property(float, get_scale, set_scale)

    def set_colors(self, idle_color, contract_color, relax_color):
        self._color_idle = QColor(idle_color)
        self._color_contract = QColor(contract_color)
        self._color_relax = QColor(relax_color)
        self.update()

    def set_state(self, phase, progress, current_rep, total_reps):
        old_phase = self._phase
        self._phase = phase
        self._progress = progress
        self._current_rep = current_rep
        self._total_reps = total_reps

        if phase != old_phase:
            self._anim.stop()
            if phase == Phase.CONTRACTING:
                self._anim.setStartValue(self._scale)
                self._anim.setEndValue(1.0)
                self._anim.setDuration(int(self._contract_duration * 1000))
            elif phase == Phase.RELAXING:
                self._anim.setStartValue(self._scale)
                self._anim.setEndValue(0.55)
                self._anim.setDuration(int(self._relax_duration * 1000))
            elif phase == Phase.IDLE:
                self._anim.setStartValue(self._scale)
                self._anim.setEndValue(0.6)
                self._anim.setDuration(800)
            self._anim.start()
        self.update()

    def set_durations(self, contract, relax):
        self._contract_duration = contract
        self._relax_duration = relax

    def _lerp_color(self, c1: QColor, c2: QColor, t: float) -> QColor:
        r = int(c1.red() + (c2.red() - c1.red()) * t)
        g = int(c1.green() + (c2.green() - c1.green()) * t)
        b = int(c1.blue() + (c2.blue() - c1.blue()) * t)
        return QColor(r, g, b)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        cx, cy = self.width() / 2, self.height() / 2
        base_radius = 100
        radius = base_radius * self._scale

        # ── 外圈进度环 ──
        progress_radius = base_radius + 8
        pen_width = 6

        # 背景环
        pen = QPen(QColor(50, 60, 80, 80), pen_width)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(
            int(cx - progress_radius), int(cy - progress_radius),
            int(progress_radius * 2), int(progress_radius * 2)
        )

        # 进度环
        if self._phase != Phase.IDLE:
            rep_progress = (self._current_rep - 1 + self._progress) / self._total_reps
            start_angle = 90 * 16
            span_angle = -int(rep_progress * 360 * 16)

            if self._phase == Phase.CONTRACTING:
                arc_color = QColor(self._color_contract.red(), self._color_contract.green(),
                                   self._color_contract.blue(), 200)
            else:
                arc_color = QColor(self._color_relax.red(), self._color_relax.green(),
                                   self._color_relax.blue(), 200)

            pen = QPen(arc_color, pen_width)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.drawArc(
                int(cx - progress_radius), int(cy - progress_radius),
                int(progress_radius * 2), int(progress_radius * 2),
                start_angle, span_angle
            )

        # ── 主圆环 ──
        gradient = QRadialGradient(cx, cy, radius)

        if self._phase == Phase.CONTRACTING:
            p = self._progress
            base_color = self._lerp_color(self._color_idle, self._color_contract, p)
            gradient.setColorAt(0, QColor(base_color.red(), base_color.green(), base_color.blue(), 240))
            mid_color = self._lerp_color(self._color_idle, self._color_contract, min(1.0, p + 0.3))
            gradient.setColorAt(0.5, QColor(mid_color.red(), mid_color.green(), mid_color.blue(), 200))
            gradient.setColorAt(1, QColor(base_color.red(), base_color.green(), base_color.blue(), 100))
        elif self._phase == Phase.RELAXING:
            p = self._progress
            base_color = self._lerp_color(self._color_contract, self._color_relax, p)
            gradient.setColorAt(0, QColor(base_color.red(), base_color.green(), base_color.blue(), 240))
            mid_color = self._lerp_color(self._color_contract, self._color_relax, min(1.0, p + 0.3))
            gradient.setColorAt(0.5, QColor(mid_color.red(), mid_color.green(), mid_color.blue(), 200))
            gradient.setColorAt(1, QColor(base_color.red(), base_color.green(), base_color.blue(), 100))
        else:
            c = self._color_idle
            gradient.setColorAt(0, QColor(c.red(), c.green(), c.blue(), 220))
            gradient.setColorAt(0.5, QColor(max(0, c.red()-30), max(0, c.green()-30), max(0, c.blue()-30), 180))
            gradient.setColorAt(1, QColor(max(0, c.red()-50), max(0, c.green()-50), max(0, c.blue()-50), 80))

        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(
            int(cx - radius), int(cy - radius),
            int(radius * 2), int(radius * 2)
        )

        # ── 内圈效果 ──
        inner_radius = radius * 0.45
        if self._phase == Phase.CONTRACTING:
            inner_gradient = QRadialGradient(cx, cy, inner_radius)
            p = self._progress
            cc = self._color_contract
            inner_gradient.setColorAt(0, QColor(cc.red(), cc.green(), cc.blue(), int(150 + p * 80)))
            inner_gradient.setColorAt(1, QColor(cc.red(), cc.green(), cc.blue(), 0))
            painter.setBrush(inner_gradient)
        elif self._phase == Phase.RELAXING:
            inner_gradient = QRadialGradient(cx, cy, inner_radius)
            p = self._progress
            rc = self._color_relax
            inner_gradient.setColorAt(0, QColor(rc.red(), rc.green(), rc.blue(), int(200 - p * 100)))
            inner_gradient.setColorAt(1, QColor(rc.red(), rc.green(), rc.blue(), 0))
            painter.setBrush(inner_gradient)
        else:
            inner_gradient = QRadialGradient(cx, cy, inner_radius)
            c = self._color_idle
            inner_gradient.setColorAt(0, QColor(c.red(), c.green(), c.blue(), 120))
            inner_gradient.setColorAt(1, QColor(c.red(), c.green(), c.blue(), 0))
            painter.setBrush(inner_gradient)

        painter.drawEllipse(
            int(cx - inner_radius), int(cy - inner_radius),
            int(inner_radius * 2), int(inner_radius * 2)
        )

        # ── 中心文字 ──
        painter.setPen(QColor(255, 255, 255, 230))
        if self._phase == Phase.CONTRACTING:
            remaining = max(0, self._contract_duration * (1.0 - self._progress))
            painter.setFont(QFont('Microsoft YaHei', 14, QFont.Bold))
            painter.drawText(self.rect().adjusted(0, -40, 0, -40), Qt.AlignCenter, '收缩')
            painter.setFont(QFont('Microsoft YaHei', 22, QFont.Bold))
            painter.drawText(self.rect().adjusted(0, -5, 0, -5), Qt.AlignCenter, f'{remaining:.1f}s')
            painter.setFont(QFont('Microsoft YaHei', 11))
            painter.drawText(self.rect().adjusted(0, 30, 0, 30), Qt.AlignCenter, f'第 {self._current_rep}/{self._total_reps} 次')
        elif self._phase == Phase.RELAXING:
            remaining = max(0, self._relax_duration * (1.0 - self._progress))
            painter.setFont(QFont('Microsoft YaHei', 14, QFont.Bold))
            painter.drawText(self.rect().adjusted(0, -40, 0, -40), Qt.AlignCenter, '放松')
            painter.setFont(QFont('Microsoft YaHei', 22, QFont.Bold))
            painter.drawText(self.rect().adjusted(0, -5, 0, -5), Qt.AlignCenter, f'{remaining:.1f}s')
            painter.setFont(QFont('Microsoft YaHei', 11))
            painter.drawText(self.rect().adjusted(0, 30, 0, 30), Qt.AlignCenter, f'第 {self._current_rep}/{self._total_reps} 次')
        else:
            painter.setFont(QFont('Microsoft YaHei', 16, QFont.Bold))
            painter.drawText(self.rect(), Qt.AlignCenter, '准备开始')

        painter.end()


class MainWindow(QMainWindow):
    """主窗口"""

    # 打卡信号
    check_in_clicked = Signal()

    def __init__(self, engine: ExerciseEngine, tray_icon: AnimatedTrayIcon, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.tray_icon = tray_icon
        self._completed_rounds = 0

        self.setWindowTitle('运动助手')
        self.setMinimumSize(400, 600)
        self.resize(420, 640)

        self._center_window()
        self._setup_ui()

        # 连接引擎信号
        self.engine.phase_changed.connect(self._on_phase_changed)
        self.engine.tick.connect(self._on_tick)
        self.engine.round_done.connect(self._on_round_done)
        self.engine.all_done.connect(self._on_all_done)

    def _center_window(self):
        from PySide6.QtGui import QScreen
        screen = QScreen.availableGeometry(self.screen() if self.screen() else None)
        if screen:
            x = (screen.width() - self.width()) // 2
            y = (screen.height() - self.height()) // 2
            self.move(x, y)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 20, 24, 20)

        # 标题
        title = QLabel('运动助手')
        title.setFont(QFont('Microsoft YaHei', 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet('color: #E0E8F0;')
        layout.addWidget(title)

        # 呼吸动画
        self.breathing = BreathingWidget()
        self.breathing.set_durations(self.engine.contract_duration, self.engine.relax_duration)
        layout.addWidget(self.breathing, alignment=Qt.AlignCenter)

        # 当前组信息
        self.round_label = QLabel(f'第 1/{self.engine.target_rounds} 组')
        self.round_label.setFont(QFont('Microsoft YaHei', 13))
        self.round_label.setAlignment(Qt.AlignCenter)
        self.round_label.setStyleSheet('color: #A0B0C0;')
        layout.addWidget(self.round_label)

        # 今日进度
        progress_layout = QHBoxLayout()
        self.progress_label = QLabel(f'今日进度: 0/{self.engine.target_rounds} 组')
        self.progress_label.setFont(QFont('Microsoft YaHei', 11))
        self.progress_label.setStyleSheet('color: #8899AA;')
        progress_layout.addWidget(self.progress_label)

        self.daily_progress = QProgressBar()
        self.daily_progress.setMaximum(self.engine.target_rounds)
        self.daily_progress.setValue(0)
        self.daily_progress.setTextVisible(False)
        self.daily_progress.setFixedHeight(8)
        self.daily_progress.setStyleSheet('''
            QProgressBar { background: #2A3545; border-radius: 4px; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #4A9EFF, stop:1 #7B61FF); border-radius: 4px; }
        ''')
        progress_layout.addWidget(self.daily_progress, 1)
        layout.addLayout(progress_layout)

        # 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.btn_start = QPushButton('开始')
        self.btn_start.setFont(QFont('Microsoft YaHei', 12, QFont.Bold))
        self.btn_start.setMinimumHeight(44)
        self.btn_start.setStyleSheet('''
            QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #4A9EFF, stop:1 #3578E5); color: white; border-radius: 8px; border: none; }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #5AAEFF, stop:1 #4588F5); }
            QPushButton:pressed { background: #2D68C8; }
        ''')

        self.btn_pause = QPushButton('暂停')
        self.btn_pause.setFont(QFont('Microsoft YaHei', 12))
        self.btn_pause.setMinimumHeight(44)
        self.btn_pause.setEnabled(False)
        self.btn_pause.setStyleSheet('''
            QPushButton { background: #2A3545; color: #A0B0C0; border-radius: 8px; border: none; }
            QPushButton:hover { background: #354555; }
            QPushButton:disabled { background: #1E2A38; color: #506070; }
        ''')

        self.btn_stop = QPushButton('停止')
        self.btn_stop.setFont(QFont('Microsoft YaHei', 12))
        self.btn_stop.setMinimumHeight(44)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet('''
            QPushButton { background: #2A3545; color: #FF6B6B; border-radius: 8px; border: none; }
            QPushButton:hover { background: #354555; }
            QPushButton:disabled { background: #1E2A38; color: #506070; }
        ''')

        self.btn_start.clicked.connect(self._on_start)
        self.btn_pause.clicked.connect(self._on_pause)
        self.btn_stop.clicked.connect(self._on_stop)

        btn_layout.addWidget(self.btn_start)
        btn_layout.addWidget(self.btn_pause)
        btn_layout.addWidget(self.btn_stop)
        layout.addLayout(btn_layout)

        # 打卡按钮
        self.btn_checkin = QPushButton('打卡记录运动')
        self.btn_checkin.setFont(QFont('Microsoft YaHei', 11, QFont.Bold))
        self.btn_checkin.setMinimumHeight(40)
        self.btn_checkin.setStyleSheet('''
            QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #4ECDC4, stop:1 #44B09E); color: white; border-radius: 8px; border: none; }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #5EDDD4, stop:1 #54C0AE); }
            QPushButton:pressed { background: #3A9E96; }
        ''')
        self.btn_checkin.clicked.connect(self._on_checkin)
        layout.addWidget(self.btn_checkin)

        # 底部按钮
        bottom_layout = QHBoxLayout()

        self.btn_history = QPushButton('历史记录')
        self.btn_history.setFont(QFont('Microsoft YaHei', 10))
        self.btn_history.setStyleSheet('''
            QPushButton { background: transparent; color: #7A8A9A; border: 1px solid #354555;
                border-radius: 6px; padding: 6px 16px; }
            QPushButton:hover { color: #A0B0C0; border-color: #4A5A6A; }
        ''')

        self.btn_settings = QPushButton('设置')
        self.btn_settings.setFont(QFont('Microsoft YaHei', 10))
        self.btn_settings.setStyleSheet('''
            QPushButton { background: transparent; color: #7A8A9A; border: 1px solid #354555;
                border-radius: 6px; padding: 6px 16px; }
            QPushButton:hover { color: #A0B0C0; border-color: #4A5A6A; }
        ''')

        bottom_layout.addWidget(self.btn_history)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.btn_settings)
        layout.addLayout(bottom_layout)

        # 整体深色背景
        self.setStyleSheet('''
            QMainWindow { background: #0D1117; }
            QWidget { background: transparent; }
        ''')

    def set_completed_rounds(self, count):
        """设置已完成组数（恢复时用）"""
        self._completed_rounds = count
        self.daily_progress.setValue(count)
        self.progress_label.setText(f'今日进度: {count}/{self.engine.target_rounds} 组')

    def update_engine_settings(self):
        """引擎参数更新后刷新 UI"""
        self.breathing.set_durations(self.engine.contract_duration, self.engine.relax_duration)
        self.daily_progress.setMaximum(self.engine.target_rounds)
        self.round_label.setText(f'第 {self._completed_rounds + 1}/{self.engine.target_rounds} 组')
        self.progress_label.setText(f'今日进度: {self._completed_rounds}/{self.engine.target_rounds} 组')

    def update_colors(self, idle_color, contract_color, relax_color):
        """更新动画颜色"""
        self.breathing.set_colors(idle_color, contract_color, relax_color)

    # ── 按钮事件 ──

    def _on_start(self):
        self.engine.start(start_round=self._completed_rounds)
        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_stop.setEnabled(True)
        self.btn_pause.setText('暂停')

    def _on_pause(self):
        if self.engine.is_paused:
            self.engine.resume()
            self.btn_pause.setText('暂停')
        else:
            self.engine.pause()
            self.btn_pause.setText('继续')

    def _on_stop(self):
        self.engine.stop()
        self.btn_start.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.btn_pause.setText('暂停')
        self.breathing.set_state(Phase.IDLE, 0, 0, self.engine.reps_per_round)

    def _on_checkin(self):
        """打卡"""
        self.check_in_clicked.emit()

    # ── 引擎信号 ──

    def _on_phase_changed(self, phase):
        if phase == Phase.IDLE:
            self.breathing.set_state(Phase.IDLE, 0, 0, self.engine.reps_per_round)

    def _on_tick(self, phase, progress, current_rep, total_reps):
        self.breathing.set_state(phase, progress, current_rep, total_reps)
        self.tray_icon.update_state(phase, progress, current_rep, total_reps)

    def _on_round_done(self, round_num):
        self._completed_rounds = round_num
        self.daily_progress.setValue(round_num)
        self.progress_label.setText(f'今日进度: {round_num}/{self.engine.target_rounds} 组')
        self.btn_start.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.btn_pause.setText('暂停')

        if round_num < self.engine.target_rounds:
            self.round_label.setText(f'第 {round_num + 1}/{self.engine.target_rounds} 组')
            self.btn_start.setText('下一组')

    def _on_all_done(self):
        self.btn_start.setEnabled(False)
        self.btn_start.setText('已完成')
        self.btn_pause.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.breathing.set_state(Phase.IDLE, 0, 0, self.engine.reps_per_round)

    # ── 窗口事件 ──

    def closeEvent(self, event):
        """关闭时最小化到托盘"""
        event.ignore()
        self.hide()

    def changeEvent(self, event):
        """最小化时隐藏到托盘"""
        if event.type() == event.Type.WindowStateChange:
            if self.windowState() & Qt.WindowMinimized:
                QTimer.singleShot(0, self.hide)
        super().changeEvent(event)
