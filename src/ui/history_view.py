from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCalendarWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QSizePolicy
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QColor, QBrush
from src.core.storage import Storage


class HistoryView(QDialog):
    """历史记录视图"""

    def __init__(self, storage: Storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.setWindowTitle('历史记录')
        self.setMinimumSize(500, 600)
        self.resize(550, 650)

        self._setup_ui()
        self._load_stats()
        self._highlight_calendar()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)

        # 统计信息
        stats = self.storage.get_total_stats()
        streak = self.storage.get_streak()

        stats_layout = QHBoxLayout()

        self._add_stat_card(stats_layout, '连续打卡', f'{streak} 天', '#4A9EFF')
        self._add_stat_card(stats_layout, '累计天数', f'{stats["total_days"]} 天', '#7B61FF')
        self._add_stat_card(stats_layout, '累计组数', f'{stats["total_rounds"]} 组', '#FF6B9D')
        self._add_stat_card(stats_layout, '累计次数', f'{stats["total_reps"]} 次', '#4ECDC4')

        layout.addLayout(stats_layout)

        # 日历
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setMinimumDate(QDate(2024, 1, 1))
        self.calendar.setMaximumDate(QDate.currentDate())
        self.calendar.clicked.connect(self._on_date_clicked)
        self.calendar.setStyleSheet('''
            QCalendarWidget { background: #161B22; color: #E0E8F0; border: none; }
            QCalendarWidget QToolButton { color: #E0E8F0; background: #1E2A38; border: none; padding: 6px; }
            QCalendarWidget QToolButton:hover { background: #2A3545; }
            QCalendarWidget QMenu { background: #1E2A38; color: #E0E8F0; }
            QCalendarWidget QAbstractItemView { background: #161B22; color: #E0E8F0;
                selection-background-color: #3578E5; selection-color: white; }
            QCalendarWidget QWidget#qt_calendar_navigationbar { background: #1E2A38; }
        ''')
        layout.addWidget(self.calendar)

        # 日期详情
        self.detail_label = QLabel('点击日历查看详情')
        self.detail_label.setFont(QFont('Microsoft YaHei', 11))
        self.detail_label.setStyleSheet('color: #8899AA;')
        self.detail_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.detail_label)

        # 详细记录表
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(['组号', '次数', '收缩(秒)', '放松(秒)'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setMaximumHeight(200)
        self.table.setStyleSheet('''
            QTableWidget { background: #161B22; color: #E0E8F0; border: 1px solid #2A3545;
                gridline-color: #2A3545; }
            QHeaderView::section { background: #1E2A38; color: #A0B0C0; border: none;
                padding: 6px; font-weight: bold; }
        ''')
        layout.addWidget(self.table)

        # 关闭按钮
        btn_close = QPushButton('关闭')
        btn_close.setFont(QFont('Microsoft YaHei', 11))
        btn_close.setFixedHeight(36)
        btn_close.setStyleSheet('''
            QPushButton { background: #2A3545; color: #A0B0C0; border-radius: 6px; border: none; }
            QPushButton:hover { background: #354555; }
        ''')
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)

        # 整体深色背景
        self.setStyleSheet('QDialog { background: #0D1117; }')

    def _add_stat_card(self, layout, title, value, color):
        card = QLabel()
        card.setAlignment(Qt.AlignCenter)
        card.setStyleSheet(f'''
            QLabel {{
                background: #161B22; border: 1px solid #2A3545; border-radius: 8px;
                padding: 12px; color: {color};
            }}
        ''')
        card.setFont(QFont('Microsoft YaHei', 11))
        card.setText(f'{title}\n{value}')
        card.setAlignment(Qt.AlignCenter)
        layout.addWidget(card, 1)

    def _load_stats(self):
        pass  # 已在 _setup_ui 中加载

    def _highlight_calendar(self):
        """在日历上标记已完成日期"""
        today = QDate.currentDate()
        year = today.year()
        month = today.month()
        records = self.storage.get_month_records(year, month)

        completed_dates = set()
        for r in records:
            if r['completed_rounds'] >= r['target_rounds']:
                completed_dates.add(r['date'])

        # 用 QTextCharFormat 标记
        from PySide6.QtGui import QTextCharFormat
        fmt_done = QTextCharFormat()
        fmt_done.setBackground(QBrush(QColor(40, 167, 69, 80)))
        fmt_done.setForeground(QBrush(QColor(40, 167, 69)))

        for date_str in completed_dates:
            parts = date_str.split('-')
            qdate = QDate(int(parts[0]), int(parts[1]), int(parts[2]))
            self.calendar.setDateTextFormat(qdate, fmt_done)

    def _on_date_clicked(self, qdate):
        """点击日历日期查看详情"""
        date_str = qdate.toString('yyyy-MM-dd')
        rounds = self.storage.get_round_records_by_date(date_str)

        if not rounds:
            self.detail_label.setText(f'{date_str} - 无记录')
            self.table.setRowCount(0)
            return

        self.detail_label.setText(f'{date_str} - {len(rounds)} 组')
        self.table.setRowCount(len(rounds))

        for i, r in enumerate(rounds):
            self.table.setItem(i, 0, QTableWidgetItem(f'第 {r["round_number"]} 组'))
            self.table.setItem(i, 1, QTableWidgetItem(str(r['reps'])))
            self.table.setItem(i, 2, QTableWidgetItem(f'{r["contract_duration"]:.1f}'))
            self.table.setItem(i, 3, QTableWidgetItem(f'{r["relax_duration"]:.1f}'))

            for j in range(4):
                item = self.table.item(i, j)
                item.setTextAlignment(Qt.AlignCenter)
                item.setForeground(QBrush(QColor('#A0B0C0')))
