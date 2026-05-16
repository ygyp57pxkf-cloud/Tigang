import logging
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSlider,
    QPushButton, QCheckBox, QGroupBox, QFormLayout, QSpinBox,
    QColorDialog, QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor, QPixmap, QIcon
from src.core.storage import Storage
from src.core.engine import ExerciseEngine
from src.ui.tray_icon import DEFAULT_COLORS

logger = logging.getLogger(__name__)


class ColorPickerButton(QPushButton):
    """颜色选择按钮，点击弹出颜色选择器"""

    def __init__(self, initial_color: QColor, parent=None):
        super().__init__(parent)
        self._color = QColor(initial_color)
        self.setFixedSize(48, 32)
        self._update_style()
        self.clicked.connect(self._pick_color)

    def _update_style(self):
        self.setStyleSheet(f'''
            QPushButton {{
                background: {self._color.name()};
                border: 2px solid #4A5A6A;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                border: 2px solid #6A7A8A;
            }}
        ''')

    def _pick_color(self):
        color = QColorDialog.getColor(self._color, self, '选择颜色')
        if color.isValid():
            self._color = color
            self._update_style()

    def color(self) -> QColor:
        return QColor(self._color)

    def set_color(self, color: QColor):
        self._color = QColor(color)
        self._update_style()


class SettingsDialog(QDialog):
    """设置对话框"""

    def __init__(self, storage: Storage, engine: ExerciseEngine, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.engine = engine
        self.setWindowTitle('设置')
        self.setMinimumWidth(400)
        self.setFixedSize(440, 680)

        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 20, 24, 20)

        # ── 运动参数 ──
        group_exercise = QGroupBox('运动参数')
        group_exercise.setFont(QFont('Microsoft YaHei', 11, QFont.Bold))
        group_style = '''
            QGroupBox { color: #A0B0C0; border: 1px solid #2A3545; border-radius: 8px;
                margin-top: 12px; padding-top: 20px; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }
        '''
        group_exercise.setStyleSheet(group_style)
        form = QFormLayout(group_exercise)
        form.setSpacing(12)

        self.spin_contract = QSpinBox()
        self.spin_contract.setRange(1, 15)
        self.spin_contract.setValue(5)
        self.spin_contract.setSuffix(' 秒')
        self._style_spin(self.spin_contract)
        form.addRow(self._make_label('收缩时长:'), self.spin_contract)

        self.spin_relax = QSpinBox()
        self.spin_relax.setRange(1, 15)
        self.spin_relax.setValue(5)
        self.spin_relax.setSuffix(' 秒')
        self._style_spin(self.spin_relax)
        form.addRow(self._make_label('放松时长:'), self.spin_relax)

        self.spin_reps = QSpinBox()
        self.spin_reps.setRange(1, 30)
        self.spin_reps.setValue(10)
        self.spin_reps.setSuffix(' 次')
        self._style_spin(self.spin_reps)
        form.addRow(self._make_label('每组次数:'), self.spin_reps)

        self.spin_rounds = QSpinBox()
        self.spin_rounds.setRange(1, 10)
        self.spin_rounds.setValue(3)
        self.spin_rounds.setSuffix(' 组')
        self._style_spin(self.spin_rounds)
        form.addRow(self._make_label('每日组数:'), self.spin_rounds)

        layout.addWidget(group_exercise)

        # ── 动画颜色 ──
        group_colors = QGroupBox('动画颜色')
        group_colors.setFont(QFont('Microsoft YaHei', 11, QFont.Bold))
        group_colors.setStyleSheet(group_style)
        color_form = QFormLayout(group_colors)
        color_form.setSpacing(12)

        self.color_idle = ColorPickerButton(QColor(DEFAULT_COLORS['idle']))
        color_form.addRow(self._make_label('空闲颜色:'), self.color_idle)

        self.color_contract = ColorPickerButton(QColor(DEFAULT_COLORS['contract']))
        color_form.addRow(self._make_label('收缩颜色:'), self.color_contract)

        self.color_relax = ColorPickerButton(QColor(DEFAULT_COLORS['relax']))
        color_form.addRow(self._make_label('放松颜色:'), self.color_relax)

        # 重置默认颜色按钮
        btn_reset_colors = QPushButton('恢复默认颜色')
        btn_reset_colors.setFont(QFont('Microsoft YaHei', 9))
        btn_reset_colors.setStyleSheet('''
            QPushButton { background: transparent; color: #7A8A9A; border: 1px solid #354555;
                border-radius: 4px; padding: 4px 10px; }
            QPushButton:hover { color: #A0B0C0; border-color: #4A5A6A; }
        ''')
        btn_reset_colors.clicked.connect(self._reset_colors)
        color_form.addRow('', btn_reset_colors)

        layout.addWidget(group_colors)

        # ── 其他设置 ──
        group_other = QGroupBox('其他')
        group_other.setFont(QFont('Microsoft YaHei', 11, QFont.Bold))
        group_other.setStyleSheet(group_style)
        other_layout = QVBoxLayout(group_other)

        self.chk_autostart = QCheckBox('开机自启动')
        self.chk_autostart.setStyleSheet('color: #A0B0C0;')
        other_layout.addWidget(self.chk_autostart)

        self.chk_sound = QCheckBox('声音提醒')
        self.chk_sound.setChecked(True)
        self.chk_sound.setStyleSheet('color: #A0B0C0;')
        other_layout.addWidget(self.chk_sound)

        layout.addWidget(group_other)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()

        btn_save = QPushButton('保存')
        btn_save.setFont(QFont('Microsoft YaHei', 11, QFont.Bold))
        btn_save.setFixedHeight(38)
        btn_save.setStyleSheet('''
            QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #4A9EFF, stop:1 #3578E5); color: white; border-radius: 6px; border: none; }
            QPushButton:hover { background: #5AAEFF; }
        ''')
        btn_save.clicked.connect(self._save)

        btn_cancel = QPushButton('取消')
        btn_cancel.setFont(QFont('Microsoft YaHei', 11))
        btn_cancel.setFixedHeight(38)
        btn_cancel.setStyleSheet('''
            QPushButton { background: #2A3545; color: #A0B0C0; border-radius: 6px; border: none; }
            QPushButton:hover { background: #354555; }
        ''')
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

        # 整体深色背景
        self.setStyleSheet('QDialog { background: #0D1117; }')

    def _make_label(self, text):
        label = QLabel(text)
        label.setStyleSheet('color: #8899AA; font-size: 13px;')
        return label

    def _style_spin(self, spin):
        spin.setStyleSheet('''
            QSpinBox { background: #1E2A38; color: #E0E8F0; border: 1px solid #2A3545;
                border-radius: 4px; padding: 4px 8px; min-width: 80px; }
            QSpinBox::up-button, QSpinBox::down-button { background: #2A3545; border: none; width: 20px; }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: #354555; }
        ''')

    def _reset_colors(self):
        self.color_idle.set_color(QColor(DEFAULT_COLORS['idle']))
        self.color_contract.set_color(QColor(DEFAULT_COLORS['contract']))
        self.color_relax.set_color(QColor(DEFAULT_COLORS['relax']))

    def _load_settings(self):
        self.spin_contract.setValue(int(self.storage.get_setting('contract_duration', '5')))
        self.spin_relax.setValue(int(self.storage.get_setting('relax_duration', '5')))
        self.spin_reps.setValue(int(self.storage.get_setting('reps_per_round', '10')))
        self.spin_rounds.setValue(int(self.storage.get_setting('target_rounds', '3')))
        self.chk_autostart.setChecked(self.storage.get_setting('autostart', '0') == '1')
        self.chk_sound.setChecked(self.storage.get_setting('sound', '1') == '1')

        # 加载颜色设置
        self.color_idle.set_color(QColor(self.storage.get_setting('color_idle', DEFAULT_COLORS['idle'].name())))
        self.color_contract.set_color(QColor(self.storage.get_setting('color_contract', DEFAULT_COLORS['contract'].name())))
        self.color_relax.set_color(QColor(self.storage.get_setting('color_relax', DEFAULT_COLORS['relax'].name())))

    def _save(self):
        # 保存到数据库
        self.storage.set_setting('contract_duration', self.spin_contract.value())
        self.storage.set_setting('relax_duration', self.spin_relax.value())
        self.storage.set_setting('reps_per_round', self.spin_reps.value())
        self.storage.set_setting('target_rounds', self.spin_rounds.value())
        self.storage.set_setting('autostart', '1' if self.chk_autostart.isChecked() else '0')
        self.storage.set_setting('sound', '1' if self.chk_sound.isChecked() else '0')

        # 保存颜色
        self.storage.set_setting('color_idle', self.color_idle.color().name())
        self.storage.set_setting('color_contract', self.color_contract.color().name())
        self.storage.set_setting('color_relax', self.color_relax.color().name())

        # 更新引擎参数
        self.engine.contract_duration = float(self.spin_contract.value())
        self.engine.relax_duration = float(self.spin_relax.value())
        self.engine.reps_per_round = self.spin_reps.value()
        self.engine.target_rounds = self.spin_rounds.value()

        # 开机自启动
        self._set_autostart(self.chk_autostart.isChecked())

        self.accept()

    def _set_autostart(self, enable):
        """设置/取消开机自启动"""
        import sys
        import os

        if os.name != 'nt':
            return

        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'Software\Microsoft\Windows\CurrentVersion\Run',
                0, winreg.KEY_SET_VALUE
            )
            if enable:
                exe_path = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
                winreg.SetValueEx(key, 'ExerciseApp', 0, winreg.REG_SZ, f'"{exe_path}"')
            else:
                try:
                    winreg.DeleteValue(key, 'ExerciseApp')
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as e:
            logger.warning(f"Failed to set autostart: {e}")
