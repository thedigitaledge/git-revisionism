import os
from PySide6 import QtCore, QtGui, QtWidgets
from typing import Optional
from git_modifier.core.git_service import GitService
from git_modifier.core.models import RebasePlan
from git_modifier.core.recent_repos import add_recent_repo
from git_modifier.ui.commit_graph_view import CommitGraphView
from git_modifier.ui.commit_detail_view import CommitDetailView
from git_modifier.ui.validation_panel import ValidationPanel


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, repo_path: str = "."):
        super().__init__()
        self.git_service = GitService(repo_path)
        self._original_base_sha: Optional[str] = None
        self.setWindowTitle("Revisionism")
        self.resize(1150, 780)

        if self.git_service.is_git_repo():
            add_recent_repo(self.git_service.repo_path)

        self._init_ui()
        self._load_repository(self.git_service.repo_path)

    def _init_ui(self):
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QtWidgets.QVBoxLayout(central_widget)

        # Header bar: Repo path & Branch selection (NO Open Repository button)
        repo_bar = QtWidgets.QHBoxLayout()

        self.lbl_repo_path = QtWidgets.QLabel("Repo: -")
        self.lbl_repo_path.setStyleSheet("font-weight: bold; font-size: 13px;")

        self.lbl_branch = QtWidgets.QLabel("Branch:")
        self.cmb_branches = QtWidgets.QComboBox()
        self.cmb_branches.currentTextChanged.connect(self._on_branch_changed)

        self.btn_refresh = QtWidgets.QPushButton("🔄 Refresh")
        self.btn_refresh.clicked.connect(self._refresh_commits)

        repo_bar.addWidget(self.lbl_repo_path, stretch=1)
        repo_bar.addSpacing(15)
        repo_bar.addWidget(self.lbl_branch)
        repo_bar.addWidget(self.cmb_branches)
        repo_bar.addWidget(self.btn_refresh)

        main_layout.addLayout(repo_bar)

        # Tab Widget: Tab 1 is "Revisionism"
        self.tabs = QtWidgets.QTabWidget()

        # Tab 1: Revisionism (Graphical Network Diagram + Detail Inspector)
        tab_revisionism = QtWidgets.QWidget()
        history_layout = QtWidgets.QHBoxLayout(tab_revisionism)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)

        # Graphical commit graph view
        self.commit_graph_view = CommitGraphView()
        self.commit_graph_view.commit_selected.connect(self._on_commit_selected)

        # Commit Detail View
        self.commit_detail_view = CommitDetailView()
        self.commit_detail_view.commit_updated.connect(self._on_commit_updated)

        splitter.addWidget(self.commit_graph_view)
        splitter.addWidget(self.commit_detail_view)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        history_layout.addWidget(splitter)

        self.tabs.addTab(tab_revisionism, "Revisionism")

        # Tab 2: Validation
        self.validation_panel = ValidationPanel()
        self.validation_panel.start_validation.connect(self._on_start_validation)
        self.tabs.addTab(self.validation_panel, "Per-Commit Validation & Testing")

        main_layout.addWidget(self.tabs)

        # Bottom Bar: Safety Backups & Apply Actions
        bottom_bar = QtWidgets.QHBoxLayout()

        self.btn_backups = QtWidgets.QPushButton("Restore Safety Backup...")
        self.btn_backups.clicked.connect(self._on_restore_backup)

        self.btn_apply = QtWidgets.QPushButton("⚡ Apply Rebase Plan")
        self.btn_apply.setStyleSheet("background-color: #2b5797; color: white; font-weight: bold; font-size: 13px; padding: 6px 12px;")
        self.btn_apply.clicked.connect(self._on_apply_rebase)

        bottom_bar.addWidget(self.btn_backups)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_apply)

        main_layout.addLayout(bottom_bar)

        # Status bar
        self.statusBar().showMessage("Ready")

    def _load_repository(self, repo_path: str):
        self.git_service = GitService(repo_path)
        if not self.git_service.is_git_repo():
            self.lbl_repo_path.setText(f"Repo: {repo_path} (Invalid Git Repository)")
            self.commit_graph_view.set_commits([])
            self.commit_detail_view.set_commit(None)
            self.statusBar().showMessage("Selected path is not a valid git repository.")
            return

        self.lbl_repo_path.setText(f"Repo: {self.git_service.repo_path}")
        add_recent_repo(self.git_service.repo_path)

        # Populate branches
        self.cmb_branches.blockSignals(True)
        self.cmb_branches.clear()
        branches = self.git_service.get_branches()
        current = self.git_service.get_current_branch()

        self.cmb_branches.addItems(branches)
        if current in branches:
            self.cmb_branches.setCurrentText(current)
        self.cmb_branches.blockSignals(False)

        self._refresh_commits()

    def _refresh_commits(self):
        if not self.git_service.is_git_repo():
            return

        commits = self.git_service.get_commits(max_count=50)
        self.commit_graph_view.set_commits(commits)

        if commits:
            oldest_sha = commits[0].sha
            self._original_base_sha = self.git_service.get_base_sha(oldest_sha)
        else:
            self._original_base_sha = None

        self.statusBar().showMessage(f"Loaded {len(commits)} commits from repository.")

    def _on_branch_changed(self, branch_name: str):
        if not branch_name or not self.git_service.is_git_repo():
            return
        try:
            self.git_service._run_git(["checkout", branch_name])
            self._refresh_commits()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Branch Checkout Error", str(e))

    def _on_commit_selected(self, commit):
        diff = self.git_service.get_commit_diff(commit.sha)
        self.commit_detail_view.set_commit(commit, diff)

    def _on_commit_updated(self, commit):
        selected_node = self.commit_graph_view.get_selected_node()
        if selected_node:
            selected_node.update()

    def _on_apply_rebase(self):
        commits = self.commit_graph_view.get_commits()
        if not commits:
            QtWidgets.QMessageBox.warning(self, "No Commits", "No commits available to rebase.")
            return

        reply = QtWidgets.QMessageBox.question(
            self,
            "Confirm Rebase Plan Application",
            "Are you sure you want to apply this commit history modification?\n"
            "A safety backup branch will be created automatically before modifying commits.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )

        if reply != QtWidgets.QMessageBox.Yes:
            return

        plan = RebasePlan(commits=commits, base_sha=self._original_base_sha)
        try:
            self.statusBar().showMessage("Applying rebase plan...")
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
            self.git_service.apply_rebase_plan(plan)
            QtWidgets.QApplication.restoreOverrideCursor()

            QtWidgets.QMessageBox.information(
                self,
                "Success",
                f"Successfully updated commit history!\nSafety backup created at: {plan.backup_ref}"
            )
            self._refresh_commits()

        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, "Rebase Error", f"Failed to apply rebase plan:\n{e}")
            self._refresh_commits()

    def _on_restore_backup(self):
        backups = self.git_service.list_backup_branches()
        if not backups:
            QtWidgets.QMessageBox.information(self, "No Backups", "No safety backup branches found in repository.")
            return

        item, ok = QtWidgets.QInputDialog.getItem(
            self,
            "Restore Safety Backup",
            "Select backup branch to restore repository to:",
            backups,
            0,
            False
        )

        if ok and item:
            try:
                self.git_service.restore_backup_branch(item)
                QtWidgets.QMessageBox.information(self, "Restored", f"Successfully restored to backup branch: {item}")
                self._refresh_commits()
            except Exception as e:
                QtWidgets.QMessageBox.critical(self, "Restore Error", f"Failed to restore backup:\n{e}")

    def _on_start_validation(self, command: str):
        commits = self.commit_graph_view.get_commits()
        if not commits:
            QtWidgets.QMessageBox.warning(self, "No Commits", "No commits available for validation.")
            return

        try:
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
            results = self.git_service.validate_commits(commits, command)
            QtWidgets.QApplication.restoreOverrideCursor()

            self.validation_panel.set_results(results)
        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, "Validation Error", f"Error running validation across commits:\n{e}")
