import logging
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter
from PySide6.QtCore import QDate, Qt
from src.core.engine import ExerciseEngine, Phase
from src.core.storage import Storage
from src.ui.main_window import MainWindow
from src.ui.tray_icon import AnimatedTrayIcon, DEFAULT_COLORS
from src.ui.history_view import HistoryView
from src.ui.settings_dialog import SettingsDialog

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app_icon() -> QIcon:
    """创建应用图标"""
    size = 256
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    center = size / 2
    radius = size / 2 - 20

    # 绘制渐变圆形
    from PySide6.QtGui import QRadialGradient, QColor
    gradient = QRadialGradient(center, center, radius)
    gradient.setColorAt(0, QColor(100, 180, 255, 255))
    gradient.setColorAt(0.5, QColor(70, 140, 230, 255))
    gradient.setColorAt(1, QColor(50, 100, 200, 255))

    painter.setBrush(gradient)
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(int(center - radius), int(center - radius), int(radius * 2), int(radius * 2))

    # 内圈
    inner_radius = radius * 0.5
    inner_gradient = QRadialGradient(center, center, inner_radius)
    inner_gradient.setColorAt(0, QColor(150, 210, 255, 200))
    inner_gradient.setColorAt(1, QColor(100, 170, 255, 100))
    painter.setBrush(inner_gradient)
    painter.drawEllipse(int(center - inner_radius), int(center - inner_radius),
                       int(inner_radius * 2), int(inner_radius * 2))

    painter.end()
    return QIcon(pixmap)


class ExerciseApp:
    """主应用：组装各模块，管理生命周期"""

    def __init__(self, argv):
        self.app = QApplication(argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setApplicationName('运动助手')
        self.app.setWindowIcon(create_app_icon())

        # 核心模块
        self.storage = Storage()
        self.engine = ExerciseEngine()

        # 从数据库加载设置
        self._load_settings()

        # 确保今日记录存在
        self.storage.ensure_today_record(self.engine.target_rounds)

        # UI
        self.tray_icon = AnimatedTrayIcon()
        self.tray_icon.set_contract_duration(self.engine.contract_duration)
        self.main_window = MainWindow(self.engine, self.tray_icon)
        self.main_window.setWindowIcon(self.app.windowIcon())

        # 应用颜色设置
        self._apply_colors()

        # 连接托盘事件
        self.tray_icon.action_show.triggered.connect(self._show_main)
        self.tray_icon.action_quit.triggered.connect(self._quit)
        self.tray_icon.activated.connect(self._on_tray_activated)

        # 连接托盘菜单快捷操作
        self.tray_icon.start_clicked.connect(self._on_tray_start)
        self.tray_icon.stop_clicked.connect(self._on_tray_stop)
        self.tray_icon.settings_clicked.connect(self._show_settings)

        # 连接主窗口按钮
        self.main_window.btn_history.clicked.connect(self._show_history)
        self.main_window.btn_settings.clicked.connect(self._show_settings)
        self.main_window.check_in_clicked.connect(self._on_checkin)

        # 连接引擎完成事件
        self.engine.round_done.connect(self._on_round_done)
        self.engine.all_done.connect(self._on_all_done)

        # 恢复今日进度
        self._restore_today_progress()

        # 显示
        self.tray_icon.show()
        self.main_window.show()

        logger.info("Application started")

    def _load_settings(self):
        """从数据库加载用户设置到引擎"""
        try:
            self.engine.contract_duration = max(1.0, min(15.0,
                float(self.storage.get_setting('contract_duration', '5'))))
            self.engine.relax_duration = max(1.0, min(15.0,
                float(self.storage.get_setting('relax_duration', '5'))))
            self.engine.reps_per_round = max(1, min(30,
                int(self.storage.get_setting('reps_per_round', '10'))))
            self.engine.target_rounds = max(1, min(10,
                int(self.storage.get_setting('target_rounds', '3'))))
        except (ValueError, TypeError) as e:
            logger.warning(f"Invalid settings, using defaults: {e}")
            self.engine.contract_duration = 5.0
            self.engine.relax_duration = 5.0
            self.engine.reps_per_round = 10
            self.engine.target_rounds = 3

    def _apply_colors(self):
        """应用颜色设置到托盘和主窗口"""
        idle_str = self.storage.get_setting('color_idle', DEFAULT_COLORS['idle'].name())
        contract_str = self.storage.get_setting('color_contract', DEFAULT_COLORS['contract'].name())
        relax_str = self.storage.get_setting('color_relax', DEFAULT_COLORS['relax'].name())

        idle = QColor(idle_str) if QColor(idle_str).isValid() else QColor(DEFAULT_COLORS['idle'])
        contract = QColor(contract_str) if QColor(contract_str).isValid() else QColor(DEFAULT_COLORS['contract'])
        relax = QColor(relax_str) if QColor(relax_str).isValid() else QColor(DEFAULT_COLORS['relax'])

        self.tray_icon.set_colors(idle, contract, relax)
        self.main_window.update_colors(idle, contract, relax)

    def _restore_today_progress(self):
        """恢复今日已完成进度"""
        record = self.storage.get_today_record()
        if record:
            completed = record['completed_rounds']
            self.main_window.set_completed_rounds(completed)

    def _show_main(self):
        self.main_window.show()
        self.main_window.showNormal()
        self.main_window.activateWindow()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_main()

    def _on_tray_start(self):
        """托盘菜单开始"""
        record = self.storage.get_today_record()
        start_round = record['completed_rounds'] if record else 0
        self.engine.start(start_round=start_round)
        self.main_window.btn_start.setEnabled(False)
        self.main_window.btn_pause.setEnabled(True)
        self.main_window.btn_stop.setEnabled(True)
        self.tray_icon.set_running_state(True)
        logger.info(f"Exercise started from round {start_round}")

    def _on_tray_stop(self):
        """托盘菜单停止"""
        self.engine.stop()
        self.main_window.btn_start.setEnabled(True)
        self.main_window.btn_pause.setEnabled(False)
        self.main_window.btn_stop.setEnabled(False)
        self.main_window.breathing.set_state(Phase.IDLE, 0, 0, self.engine.reps_per_round)
        self.tray_icon.set_running_state(False)
        logger.info("Exercise stopped")

    def _show_history(self):
        dialog = HistoryView(self.storage, self.main_window)
        dialog.exec()

    def _show_settings(self):
        dialog = SettingsDialog(self.storage, self.engine, self.main_window)
        if dialog.exec() == SettingsDialog.Accepted:
            self.main_window.update_engine_settings()
            self.tray_icon.set_contract_duration(self.engine.contract_duration)
            self.storage.ensure_today_record(self.engine.target_rounds)
            self._restore_today_progress()
            self._apply_colors()
            logger.info("Settings saved")

    def _on_checkin(self):
        """打卡记录当日运动"""
        self.storage.increment_today_round(self.engine.reps_per_round)
        self.storage.add_round_record(
            self._get_today_round_count() + 1,
            self.engine.reps_per_round,
            self.engine.contract_duration,
            self.engine.relax_duration
        )
        # 刷新 UI
        self._restore_today_progress()
        self.tray_icon.showMessage(
            '打卡成功',
            f'已记录 {self.engine.reps_per_round} 次运动',
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )
        logger.info("Check-in recorded")

    def _get_today_round_count(self):
        record = self.storage.get_today_record()
        return record['completed_rounds'] if record else 0

    def _on_round_done(self, round_num):
        """完成一组后保存记录"""
        self.storage.increment_today_round(self.engine.reps_per_round)
        self.storage.add_round_record(
            round_num,
            self.engine.reps_per_round,
            self.engine.contract_duration,
            self.engine.relax_duration
        )
        self.tray_icon.set_running_state(False)
        self._restore_today_progress()
        logger.info(f"Round {round_num} completed")

    def _on_all_done(self):
        """全部完成"""
        self.tray_icon.set_running_state(False)
        self.tray_icon.showMessage(
            '恭喜完成！',
            f'今日 {self.engine.target_rounds} 组运动已全部完成！',
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )
        logger.info("All rounds completed")

    def _quit(self):
        self.engine.stop()
        self.tray_icon.stop_animation()
        self.tray_icon.hide()
        logger.info("Application quit")
        self.app.quit()

    def run(self):
        return self.app.exec()
