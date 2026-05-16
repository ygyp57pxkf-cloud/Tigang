# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Run Commands

```bash
# Install dependencies
pip install PySide6 pyinstaller

# Run the application (development)
python main.py

# Build single exe file
python -m PyInstaller build.spec --noconfirm
# Output: dist/运动助手.exe
```

## Architecture Overview

A Windows desktop exercise reminder app built with Python + PySide6 (Qt). Key design decisions:

### Core Modules (`src/core/`)

- **engine.py** - `ExerciseEngine`: State machine for contract/relax exercise cycles. Uses Qt signals (`phase_changed`, `tick`, `round_done`, `all_done`) to drive UI. Timer interval: 100ms.
- **storage.py** - `Storage`: SQLite persistence layer. Data stored in `%APPDATA%/exercise_app/records.db`. Tables: `daily_records`, `round_records`, `settings`.

### UI Modules (`src/ui/`)

- **main_window.py** - `MainWindow`: Main UI with `BreathingWidget` (custom QPainter animation). Contains control buttons and check-in functionality.
- **tray_icon.py** - `AnimatedTrayIcon`: System tray with animated icon drawn via QPainter. Emits `start_clicked`, `stop_clicked`, `settings_clicked` signals.
- **settings_dialog.py** - `SettingsDialog`: Exercise parameters + color customization. Includes `ColorPickerButton` widget.
- **history_view.py** - `HistoryView`: Calendar view with completion markers and statistics.

### Application Entry (`src/app.py`)

`ExerciseApp` class wires all modules together:
1. Initializes `Storage`, `ExerciseEngine`, `AnimatedTrayIcon`, `MainWindow`
2. Loads settings from DB into engine
3. Connects signals between components
4. Manages tray menu actions and main window lifecycle

### Signal Flow

```
ExerciseEngine.tick ──→ MainWindow._on_tick ──→ BreathingWidget.set_state
                                              └→ AnimatedTrayIcon.update_state
ExerciseEngine.round_done ──→ ExerciseApp._on_round_done ──→ Storage.increment_today_round
```

## Packaging

PyInstaller bundles into single exe (`onefile=True`, `console=False`). App icon is generated programmatically in `create_app_icon()`.
