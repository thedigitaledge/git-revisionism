import sys
import pytest
from PySide6 import QtWidgets, QtCore
from git_modifier.ui.main_window import MainWindow
from git_modifier.ui.commit_table_view import CommitTableView
from git_modifier.ui.commit_detail_view import CommitDetailView
from git_modifier.ui.validation_panel import ValidationPanel
from git_modifier.core.models import Commit, CommitAction


@pytest.fixture(scope="module")
def qapp():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv)
    yield app


def test_main_window_instantiation(qapp, tmp_path):
    # Pass path to qapp/main window
    window = MainWindow(repo_path=str(tmp_path))
    assert window is not None
    assert window.windowTitle() == "Git Commit History Modifier"


def test_table_view_selection(qapp):
    tbl = CommitTableView()
    c1 = Commit(sha="1111111111111111", short_sha="1111111", author="A", date="2025-01-01", summary="C1")
    c2 = Commit(sha="2222222222222222", short_sha="2222222", author="B", date="2025-01-02", summary="C2")
    tbl.set_commits([c1, c2])

    selected = tbl.get_selected_commit()
    assert selected is not None
    assert selected.sha == "1111111111111111"

    # Test reordering via buttons
    tbl._on_move_down()
    commits = tbl.get_commits()
    assert commits[0].sha == "2222222222222222"
    assert commits[1].sha == "1111111111111111"


def test_detail_view_editing(qapp):
    det = CommitDetailView()
    c1 = Commit(sha="1111111111111111", short_sha="1111111", author="A", date="2025-01-01", summary="Original Summary")
    det.set_commit(c1, "diff content")

    det.txt_summary.setText("New Summary")
    assert c1.effective_summary == "New Summary"
    assert c1.action == CommitAction.REWORD


def test_validation_panel(qapp):
    panel = ValidationPanel()
    assert panel.txt_command.text() == "pytest"
