from PyQt5.QtWidgets import QApplication
from app.bootstrap import build_app
import sys


def main():
    app = QApplication(sys.argv)
    window = build_app()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
