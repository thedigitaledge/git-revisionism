import sys
import os
import argparse
from PySide6 import QtWidgets
from git_modifier.ui.main_window import MainWindow
from git_modifier.ui.launcher_window import LauncherWindow


def main():
    parser = argparse.ArgumentParser(description="Revisionism - Git Commit History Modifier")
    parser.add_argument("folder", nargs="?", type=str, default=None, help="Path to Git repository folder")
    parser.add_argument("--repo", type=str, default=None, help="Path to Git repository folder")
    args = parser.parse_args()

    target_folder = args.folder or args.repo

    app = QtWidgets.QApplication(sys.argv)

    if target_folder:
        abs_folder = os.path.abspath(target_folder)
        window = MainWindow(repo_path=abs_folder)
    else:
        window = LauncherWindow()

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
