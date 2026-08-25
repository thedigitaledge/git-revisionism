import sys
import pytest
from PySide6 import QtWidgets, QtCore
from git_modifier.ui.commit_graph_view import CommitGraphView, CommitNodeItem
from git_modifier.core.models import Commit, CommitAction


@pytest.fixture(scope="module")
def qapp():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv)
    yield app


def test_graph_view_reordering(qapp):
    graph = CommitGraphView()
    c1 = Commit(sha="1111111111111111", short_sha="1111111", author="Alice", date="2025-01-01", summary="C1")
    c2 = Commit(sha="2222222222222222", short_sha="2222222", author="Bob", date="2025-01-02", summary="C2")

    graph.set_commits([c1, c2])
    assert len(graph._nodes) == 2

    # Move selected down
    graph._nodes[0].setSelected(True)
    graph._move_selected_down()

    commits = graph.get_commits()
    assert commits[0].sha == "2222222222222222"
    assert commits[1].sha == "1111111111111111"


def test_graph_view_action_change(qapp):
    graph = CommitGraphView()
    c1 = Commit(sha="1111111111111111", short_sha="1111111", author="Alice", date="2025-01-01", summary="C1")
    graph.set_commits([c1])

    graph._nodes[0].setSelected(True)
    graph._set_selected_action(CommitAction.REWORD)

    assert c1.action == CommitAction.REWORD
