import sys
import os
import pytest
from PySide6 import QtWidgets
from git_modifier.ui.launcher_window import LauncherWindow
from git_modifier.core.recent_repos import get_recent_repos, add_recent_repo, remove_recent_repo


@pytest.fixture(scope="module")
def qapp():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv)
    yield app


def test_recent_repos_manager(tmp_path):
    d1 = str(tmp_path / "repo1")
    os.makedirs(d1)

    add_recent_repo(d1)
    recent = get_recent_repos()
    assert d1 in recent

    remove_recent_repo(d1)
    recent_after = get_recent_repos()
    assert d1 not in recent_after


def test_launcher_window_init(qapp, tmp_path):
    d1 = str(tmp_path / "repo1")
    os.makedirs(d1)
    add_recent_repo(d1)

    launcher = LauncherWindow()
    assert launcher.windowTitle() == "Revisionism"
    assert launcher.list_recent.count() >= 1

    remove_recent_repo(d1)
