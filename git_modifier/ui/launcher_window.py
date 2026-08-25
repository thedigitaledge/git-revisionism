import os
from PySide6 import QtCore, QtGui, QtWidgets
from git_modifier.core.recent_repos import get_recent_repos, add_recent_repo, remove_recent_repo
from git_modifier.ui.main_window import MainWindow


class LauncherWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Revisionism")
        self.resize(650, 450)
        self._active_main_windows = []
        self._init_ui()

    def _init_ui(self):
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        layout = QtWidgets.QVBoxLayout(central_widget)
        layout.setSpacing(15)

        # Header Title
        lbl_title = QtWidgets.QLabel("Revisionism")
        lbl_title.setStyleSheet("font-size: 24px; font-weight: bold; color: #3498db;")
        lbl_subtitle = QtWidgets.QLabel("Advanced Non-Destructive Git Commit History Modifier")
        lbl_subtitle.setStyleSheet("font-size: 13px; color: #888888;")

        layout.addWidget(lbl_title)
        layout.addWidget(lbl_subtitle)

        # Recent Git Folders List
        group_recent = QtWidgets.QGroupBox("Recently Opened Git Repositories")
        group_layout = QtWidgets.QVBoxLayout(group_recent)

        self.list_recent = QtWidgets.QListWidget()
        self.list_recent.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.list_recent.itemDoubleClicked.connect(self._on_item_double_clicked)
        group_layout.addWidget(self.list_recent)

        layout.addWidget(group_recent, stretch=1)

        # Bottom Buttons
        btn_layout = QtWidgets.QHBoxLayout()

        self.btn_open_folder = QtWidgets.QPushButton("📁 Open Folder...")
        self.btn_open_folder.setStyleSheet("font-weight: bold; padding: 6px 12px;")
        self.btn_open_folder.clicked.connect(self._on_open_folder)

        self.btn_remove = QtWidgets.QPushButton("Remove from List")
        self.btn_remove.clicked.connect(self._on_remove_selected)

        self.btn_close = QtWidgets.QPushButton("Close")
        self.btn_close.clicked.connect(self.close)

        btn_layout.addWidget(self.btn_open_folder)
        btn_layout.addWidget(self.btn_remove)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

        self._refresh_recent_list()

    def _refresh_recent_list(self):
        self.list_recent.clear()
        recent_repos = get_recent_repos()
        for path in recent_repos:
            item = QtWidgets.QListWidgetItem(path)
            item.setToolTip(path)
            self.list_recent.addItem(item)

    def _on_open_folder(self):
        dir_path = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Git Repository Folder", os.path.expanduser("~"))
        if dir_path:
            self._open_repo_window(dir_path)

    def _on_item_double_clicked(self, item: QtWidgets.QListWidgetItem):
        folder_path = item.text()
        if os.path.isdir(folder_path):
            self._open_repo_window(folder_path)
        else:
            QtWidgets.QMessageBox.warning(self, "Folder Not Found", f"Directory does not exist:\n{folder_path}")
            remove_recent_repo(folder_path)
            self._refresh_recent_list()

    def _on_remove_selected(self):
        current = self.list_recent.currentItem()
        if current:
            remove_recent_repo(current.text())
            self._refresh_recent_list()

    def _open_repo_window(self, folder_path: str):
        add_recent_repo(folder_path)
        self._refresh_recent_list()

        main_win = MainWindow(repo_path=folder_path)
        main_win.show()
        self._active_main_windows.append(main_win)
