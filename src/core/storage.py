import sqlite3
import os
import logging
from datetime import datetime, date
from pathlib import Path
from contextlib import contextmanager

logger = logging.getLogger(__name__)


def get_data_dir():
    """获取数据存储目录"""
    if os.name == 'nt':
        base = os.environ.get('APPDATA', str(Path.home()))
        data_dir = os.path.join(base, 'exercise_app')
    else:
        data_dir = os.path.join(str(Path.home()), '.exercise_app')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


class Storage:
    """SQLite 数据持久化"""

    def __init__(self):
        self.db_path = os.path.join(get_data_dir(), 'records.db')
        self._init_db()

    @contextmanager
    def _get_conn(self):
        """获取数据库连接（上下文管理器）"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except Exception as e:
            logger.error(f"Database error: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_records (
                    date TEXT PRIMARY KEY,
                    completed_rounds INTEGER DEFAULT 0,
                    target_rounds INTEGER DEFAULT 3,
                    total_reps INTEGER DEFAULT 0
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS round_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    round_number INTEGER,
                    reps INTEGER,
                    contract_duration REAL,
                    relax_duration REAL,
                    completed_at TEXT
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
            conn.commit()

    # ── 设置 ──

    def get_setting(self, key, default=None):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row['value'] if row else default

    def set_setting(self, key, value):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
                (key, str(value))
            )
            conn.commit()

    def get_all_settings(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT key, value FROM settings')
            rows = cursor.fetchall()
            return {row['key']: row['value'] for row in rows}

    # ── 每日记录 ──

    def get_today_record(self):
        today = date.today().isoformat()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM daily_records WHERE date = ?', (today,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def ensure_today_record(self, target_rounds=3):
        today = date.today().isoformat()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM daily_records WHERE date = ?', (today,))
            row = cursor.fetchone()
            if not row:
                cursor.execute(
                    'INSERT INTO daily_records (date, completed_rounds, target_rounds, total_reps) VALUES (?, 0, ?, 0)',
                    (today, target_rounds)
                )
                conn.commit()
            elif row['target_rounds'] != target_rounds:
                cursor.execute(
                    'UPDATE daily_records SET target_rounds = ? WHERE date = ?',
                    (target_rounds, today)
                )
                conn.commit()

    def update_today_progress(self, completed_rounds, total_reps):
        today = date.today().isoformat()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE daily_records SET completed_rounds = ?, total_reps = ? WHERE date = ?',
                (completed_rounds, total_reps, today)
            )
            conn.commit()

    def increment_today_round(self, reps):
        """完成一组后更新今日记录"""
        today = date.today().isoformat()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE daily_records SET completed_rounds = completed_rounds + 1, total_reps = total_reps + ? WHERE date = ?',
                (reps, today)
            )
            conn.commit()

    # ── 每组详细记录 ──

    def add_round_record(self, round_number, reps, contract_duration, relax_duration):
        today = date.today().isoformat()
        now = datetime.now().strftime('%H:%M:%S')
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO round_records (date, round_number, reps, contract_duration, relax_duration, completed_at) VALUES (?, ?, ?, ?, ?, ?)',
                (today, round_number, reps, contract_duration, relax_duration, now)
            )
            conn.commit()

    # ── 历史查询 ──

    def get_month_records(self, year, month):
        """获取某月的每日记录"""
        pattern = f'{year:04d}-{month:02d}-%'
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM daily_records WHERE date LIKE ? ORDER BY date',
                (pattern,)
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_round_records_by_date(self, date_str):
        """获取某天的每组详细记录"""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM round_records WHERE date = ? ORDER BY round_number',
                (date_str,)
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_streak(self):
        """计算连续打卡天数"""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT date, completed_rounds, target_rounds FROM daily_records ORDER BY date DESC'
            )
            rows = cursor.fetchall()

        if not rows:
            return 0

        streak = 0
        expected_date = date.today()

        for row in rows:
            row_date = date.fromisoformat(row['date'])

            # 未完成目标，中断连续
            if row['completed_rounds'] < row['target_rounds']:
                break

            # 日期必须是连续的
            if row_date == expected_date:
                streak += 1
                expected_date = date.fromordinal(expected_date.toordinal() - 1)
            elif row_date == expected_date:
                # 已经是前一天了
                streak += 1
                expected_date = date.fromordinal(expected_date.toordinal() - 1)
            else:
                # 日期不连续，中断
                break

        return streak

    def get_total_stats(self):
        """获取总统计"""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as days, SUM(completed_rounds) as rounds, SUM(total_reps) as reps FROM daily_records WHERE completed_rounds >= target_rounds')
            row = cursor.fetchone()
            return {
                'total_days': row['days'] or 0,
                'total_rounds': row['rounds'] or 0,
                'total_reps': row['reps'] or 0
            }
