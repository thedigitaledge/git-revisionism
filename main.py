import sys
import argparse
from PySide6 import QtWidgets
from git_modifier.ui.main_window import MainWindow


def main():
    parser = argparse.ArgumentParser(description="PySide6 UI for Advanced Modification of Git Commits")
    parser.add_argument("--repo", type=str, default=".", help="Path to Git repository")
    args = parser.parse_args()

    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(repo_path=args.repo)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
