# 提肛助手 / Tigang Assistant

[中文](#中文) | [English](#english)

---

## 中文

### 简介

提肛助手是一款基于 Python + PySide6 (Qt) 开发的 Windows 桌面应用，帮助用户进行提肛运动的计时与提醒。通过可视化的呼吸动画引导，配合系统托盘驻留功能，让用户在工作间隙也能轻松锻炼。

### 功能特性

- **运动计时引导** - 收缩/放松循环计时，可自定义时长
- **呼吸动画** - QPainter 绘制的流畅呼吸引导动画
- **系统托盘驻留** - 最小化到托盘，带动画图标
- **数据持久化** - SQLite 存储运动记录，支持历史查看
- **日历视图** - 查看每日完成情况与统计数据
- **自定义设置** - 运动参数、颜色主题可调节

### 安装与运行

#### 方式一：直接运行 (需要 Python 环境)

```bash
# 安装依赖
pip install PySide6

# 运行应用
python main.py
```

#### 方式二：打包为 EXE

```bash
# 安装打包工具
pip install PySide6 pyinstaller

# 打包为单个 exe 文件
python -m PyInstaller build.spec --noconfirm

# 输出位置: dist/运动助手.exe
```

### 项目结构

```
提肛/
├── main.py           # 程序入口
├── build.spec        # PyInstaller 配置
├── requirements.txt  # 依赖列表
└── src/
    ├── app.py        # 应用主类，组件装配
    ├── core/
    │   ├── engine.py   # 运动引擎（状态机）
    │   └── storage.py  # SQLite 数据持久化
    └── ui/
        ├── main_window.py    # 主窗口 + 呼吸动画
        ├── tray_icon.py      # 系统托盘图标
        ├── settings_dialog.py # 设置对话框
        └── history_view.py   # 历史记录视图
```

### 技术栈

- **Python 3.x**
- **PySide6** - Qt6 Python 绑定
- **SQLite** - 数据存储

### 数据存储

运动记录存储于：`%APPDATA%/exercise_app/records.db`

数据库表结构：
- `daily_records` - 每日记录
- `round_records` - 每轮详情
- `settings` - 用户设置

### 许可证

MIT License

---

## English

### Introduction

Tigang Assistant is a Windows desktop application built with Python + PySide6 (Qt), designed to help users time and track their pelvic floor exercises (Kegel exercises). With visual breathing animation guidance and system tray integration, users can easily exercise during work breaks.

### Features

- **Exercise Timer** - Configurable contract/relax cycle timing
- **Breathing Animation** - Smooth QPainter-drawn breathing guide
- **System Tray** - Minimize to tray with animated icon
- **Data Persistence** - SQLite storage for exercise history
- **Calendar View** - View daily completion and statistics
- **Customizable Settings** - Adjust exercise parameters and color themes

### Installation & Usage

#### Option 1: Run with Python

```bash
# Install dependencies
pip install PySide6

# Run application
python main.py
```

#### Option 2: Build as EXE

```bash
# Install build tools
pip install PySide6 pyinstaller

# Build single executable
python -m PyInstaller build.spec --noconfirm

# Output: dist/运动助手.exe
```

### Project Structure

```
tigang/
├── main.py           # Entry point
├── build.spec        # PyInstaller config
├── requirements.txt  # Dependencies
└── src/
    ├── app.py        # Main app class
    ├── core/
    │   ├── engine.py   # Exercise engine (state machine)
    │   └── storage.py  # SQLite persistence
    └── ui/
        ├── main_window.py    # Main window + breathing animation
        ├── tray_icon.py      # System tray icon
        ├── settings_dialog.py # Settings dialog
        └── history_view.py   # History view
```

### Tech Stack

- **Python 3.x**
- **PySide6** - Qt6 Python bindings
- **SQLite** - Data storage

### Data Storage

Records are stored at: `%APPDATA%/exercise_app/records.db`

Database tables:
- `daily_records` - Daily records
- `round_records` - Round details
- `settings` - User settings

### License

MIT License
