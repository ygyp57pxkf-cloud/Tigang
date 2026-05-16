import time
from PySide6.QtCore import QObject, QTimer, Signal
from enum import Enum


class Phase(Enum):
    IDLE = 'idle'
    CONTRACTING = 'contracting'
    RELAXING = 'relaxing'


class ExerciseEngine(QObject):
    """运动引擎：管理收缩/放松循环的状态机"""

    # 信号
    phase_changed = Signal(Phase)          # 阶段切换
    tick = Signal(Phase, float, int, int)  # 阶段, 进度(0-1), 当前次, 总次数
    round_done = Signal(int)               # 完成一组，参数为组号
    all_done = Signal()                    # 全部完成

    def __init__(self, parent=None):
        super().__init__(parent)
        # 默认参数
        self.contract_duration = 5.0   # 收缩时长(秒)
        self.relax_duration = 5.0      # 放松时长(秒)
        self.reps_per_round = 10       # 每组次数
        self.target_rounds = 3         # 每日组数

        # 运行状态
        self._phase = Phase.IDLE
        self._current_rep = 0
        self._current_round = 0
        self._phase_start_time = 0.0   # 当前阶段开始时间
        self._is_paused = False
        self._paused_elapsed = 0.0     # 暂停时已过时间

        # 计时器 100ms 间隔
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._on_tick)

    @property
    def phase(self):
        return self._phase

    @property
    def current_rep(self):
        return self._current_rep

    @property
    def current_round(self):
        return self._current_round

    @property
    def is_running(self):
        return self._phase != Phase.IDLE

    @property
    def is_paused(self):
        return self._is_paused

    @property
    def completed_rounds(self):
        return self._current_round

    def start(self, start_round=0):
        """开始运动，可指定从第几组开始（用于恢复）"""
        self._current_round = start_round
        self._current_rep = 0
        self._is_paused = False
        self._paused_elapsed = 0.0
        self._start_rep()

    def pause(self):
        """暂停"""
        if self.is_running and not self._is_paused:
            self._is_paused = True
            # 记录暂停时的已过时间
            self._paused_elapsed = time.time() - self._phase_start_time
            self._timer.stop()

    def resume(self):
        """恢复"""
        if self._is_paused:
            self._is_paused = False
            # 调整开始时间，保持进度
            self._phase_start_time = time.time() - self._paused_elapsed
            self._timer.start()

    def stop(self):
        """停止运动"""
        self._timer.stop()
        self._phase = Phase.IDLE
        self._current_rep = 0
        self._paused_elapsed = 0.0
        self._is_paused = False
        self.phase_changed.emit(Phase.IDLE)

    def _start_rep(self):
        """开始一次收缩"""
        self._current_rep += 1
        self._phase = Phase.CONTRACTING
        self._phase_start_time = time.time()
        self._paused_elapsed = 0.0
        self._timer.start()
        self.phase_changed.emit(Phase.CONTRACTING)
        self.tick.emit(Phase.CONTRACTING, 0.0, self._current_rep, self.reps_per_round)

    def _on_tick(self):
        """每 100ms 触发"""
        elapsed = time.time() - self._phase_start_time

        if self._phase == Phase.CONTRACTING:
            progress = min(elapsed / self.contract_duration, 1.0)
            self.tick.emit(Phase.CONTRACTING, progress, self._current_rep, self.reps_per_round)

            if elapsed >= self.contract_duration:
                self._phase = Phase.RELAXING
                self._phase_start_time = time.time()
                self.phase_changed.emit(Phase.RELAXING)
                self.tick.emit(Phase.RELAXING, 0.0, self._current_rep, self.reps_per_round)

        elif self._phase == Phase.RELAXING:
            progress = min(elapsed / self.relax_duration, 1.0)
            self.tick.emit(Phase.RELAXING, progress, self._current_rep, self.reps_per_round)

            if elapsed >= self.relax_duration:
                # 一次完整收缩+放松完成
                if self._current_rep >= self.reps_per_round:
                    self._finish_round()
                else:
                    # 开始下一次收缩
                    self._start_rep()
                    return

    def _finish_round(self):
        """完成一组"""
        self._timer.stop()
        self._current_round += 1
        self.round_done.emit(self._current_round)

        if self._current_round >= self.target_rounds:
            self._phase = Phase.IDLE
            self.all_done.emit()
        else:
            # 短暂休息后自动开始下一组（或等待用户手动开始）
            self._phase = Phase.IDLE
            self._current_rep = 0
