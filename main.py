import sys
import os


def main():
    # 高 DPI 支持
    os.environ['QT_ENABLE_HIGHDPI_SCALING'] = '1'

    # 确保打包后能找到 src 目录
    if getattr(sys, 'frozen', False):
        application_path = sys._MEIPASS
    else:
        application_path = os.path.dirname(os.path.abspath(__file__))

    sys.path.insert(0, application_path)

    from src.app import ExerciseApp

    app = ExerciseApp(sys.argv)
    sys.exit(app.run())


if __name__ == '__main__':
    main()
