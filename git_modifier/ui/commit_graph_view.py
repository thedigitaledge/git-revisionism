from PySide6 import QtCore, QtGui, QtWidgets
from typing import List, Optional
from git_modifier.core.models import Commit, CommitAction


class CommitNodeItem(QtWidgets.QGraphicsRectItem):
    NODE_WIDTH = 280
    NODE_HEIGHT = 65

    def __init__(self, commit: Commit, index: int, graph_view, parent=None):
        super().__init__(0, 0, self.NODE_WIDTH, self.NODE_HEIGHT, parent)
        self.commit = commit
        self.index = index
        self.graph_view = graph_view

        self.setFlags(
            QtWidgets.QGraphicsItem.ItemIsSelectable |
            QtWidgets.QGraphicsItem.ItemIsMovable |
            QtWidgets.QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setCursor(QtCore.Qt.OpenHandCursor)

        self._update_appearance()

    def _update_appearance(self):
        # Color coding based on action
        bg_color = QtGui.QColor("#2b2b2b")
        border_color = QtGui.QColor("#007acc")

        if self.commit.action == CommitAction.DROP:
            bg_color = QtGui.QColor("#4a1f1f")
            border_color = QtGui.QColor("#e74c3c")
        elif self.commit.action in (CommitAction.SQUASH, CommitAction.FIXUP):
            bg_color = QtGui.QColor("#1f3a4b")
            border_color = QtGui.QColor("#3498db")
        elif self.commit.action == CommitAction.REWORD:
            bg_color = QtGui.QColor("#2c3e50")
            border_color = QtGui.QColor("#f39c12")

        if self.isSelected():
            border_color = QtGui.QColor("#f1c40f")

        self.setBrush(QtGui.QBrush(bg_color))
        self.setPen(QtGui.QPen(border_color, 2))

    def paint(self, painter, option, widget=None):
        self._update_appearance()
        super().paint(painter, option, widget)

        # Draw inner text
        painter.setPen(QtGui.QColor("#ffffff"))

        font_sha = QtGui.QFont("Monospace", 9, QtGui.QFont.Bold)
        painter.setFont(font_sha)
        sha_text = f"[{self.commit.action.value.upper()}] {self.commit.short_sha}"
        painter.drawText(10, 20, sha_text)

        font_summary = QtGui.QFont("Sans-Serif", 9)
        painter.setFont(font_summary)
        metrics = painter.fontMetrics()
        elided_summary = metrics.elidedText(self.commit.effective_summary, QtCore.Qt.ElideRight, self.NODE_WIDTH - 20)
        painter.drawText(10, 40, elided_summary)

        font_author = QtGui.QFont("Sans-Serif", 8)
        painter.setFont(font_author)
        painter.setPen(QtGui.QColor("#aaaaaa"))
        author_text = f"{self.commit.author} • {self.commit.date}"
        painter.drawText(10, 56, author_text)

    def contextMenuEvent(self, event: QtWidgets.QGraphicsSceneContextMenuEvent):
        menu = QtWidgets.QMenu()
        menu.setTitle("Alter Commit Action")

        act_pick = menu.addAction("Pick")
        act_reword = menu.addAction("Reword")
        act_squash = menu.addAction("Squash")
        act_fixup = menu.addAction("Fixup")
        act_drop = menu.addAction("Drop")

        selected = menu.exec_(event.screenPos())
        if selected == act_pick:
            self.commit.action = CommitAction.PICK
        elif selected == act_reword:
            self.commit.action = CommitAction.REWORD
        elif selected == act_squash:
            self.commit.action = CommitAction.SQUASH
        elif selected == act_fixup:
            self.commit.action = CommitAction.FIXUP
        elif selected == act_drop:
            self.commit.action = CommitAction.DROP

        self.update()
        self.graph_view._update_connections()

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent):
        if event.button() == QtCore.Qt.LeftButton:
            self.setCursor(QtCore.Qt.ClosedHandCursor)
            self.graph_view._on_node_selected(self)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent):
        self.setCursor(QtCore.Qt.OpenHandCursor)
        super().mouseReleaseEvent(event)
        self.graph_view._reorder_from_drag(self)

    def itemChange(self, change, value):
        if change == QtWidgets.QGraphicsItem.ItemPositionHasChanged:
            self.graph_view._update_connections()
        return super().itemChange(change, value)


class CommitGraphView(QtWidgets.QWidget):
    commit_selected = QtCore.Signal(object)  # Emits selected Commit object

    def __init__(self, parent=None):
        super().__init__(parent)
        self._commits: List[Commit] = []
        self._nodes: List[CommitNodeItem] = []
        self._edges: List[QtWidgets.QGraphicsLineItem] = []
        self._init_ui()

    def _init_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Controls bar
        ctrl_layout = QtWidgets.QHBoxLayout()
        self.btn_move_up = QtWidgets.QPushButton("▲ Move Up")
        self.btn_move_down = QtWidgets.QPushButton("▼ Move Down")
        self.btn_move_up.clicked.connect(self._move_selected_up)
        self.btn_move_down.clicked.connect(self._move_selected_down)

        ctrl_layout.addWidget(self.btn_move_up)
        ctrl_layout.addWidget(self.btn_move_down)
        ctrl_layout.addSpacing(15)

        for act in CommitAction:
            btn = QtWidgets.QPushButton(act.value.capitalize())
            btn.clicked.connect(lambda _, a=act: self._set_selected_action(a))
            ctrl_layout.addWidget(btn)

        ctrl_layout.addStretch()
        layout.addLayout(ctrl_layout)

        # Graphics Scene & View
        self.scene = QtWidgets.QGraphicsScene(self)
        self.graphics_view = QtWidgets.QGraphicsView(self.scene)
        self.graphics_view.setRenderHint(QtGui.QPainter.Antialiasing)
        self.graphics_view.setDragMode(QtWidgets.QGraphicsView.RubberBandDrag)

        layout.addWidget(self.graphics_view)

    def set_commits(self, commits: List[Commit]):
        self._commits = commits
        self.rebuild_graph()

    def get_commits(self) -> List[Commit]:
        return self._commits

    def rebuild_graph(self):
        self.scene.clear()
        self._nodes.clear()
        self._edges.clear()

        y_spacing = 90
        x_pos = 100

        for idx, commit in enumerate(self._commits):
            node = CommitNodeItem(commit, idx, self)
            node.setPos(x_pos, idx * y_spacing)
            self.scene.addItem(node)
            self._nodes.append(node)

        self._update_connections()
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-50, -50, 50, 50))

        if self._nodes:
            self._nodes[0].setSelected(True)
            self._on_node_selected(self._nodes[0])

    def _update_connections(self):
        # Remove old edge lines
        for edge in self._edges:
            self.scene.removeItem(edge)
        self._edges.clear()

        pen = QtGui.QPen(QtGui.QColor("#555555"), 2, QtCore.Qt.DashLine)

        # Draw directed edges between consecutive commits in history sequence
        for i in range(len(self._nodes) - 1):
            n1 = self._nodes[i]
            n2 = self._nodes[i + 1]

            p1 = n1.pos() + QtCore.QPointF(CommitNodeItem.NODE_WIDTH / 2, CommitNodeItem.NODE_HEIGHT)
            p2 = n2.pos() + QtCore.QPointF(CommitNodeItem.NODE_WIDTH / 2, 0)

            line = self.scene.addLine(QtCore.QLineF(p1, p2), pen)
            self._edges.append(line)

    def _on_node_selected(self, node: CommitNodeItem):
        self.commit_selected.emit(node.commit)

    def get_selected_node(self) -> Optional[CommitNodeItem]:
        selected = self.scene.selectedItems()
        for item in selected:
            if isinstance(item, CommitNodeItem):
                return item
        return None

    def _set_selected_action(self, action: CommitAction):
        node = self.get_selected_node()
        if node:
            node.commit.action = action
            node.update()
            self._update_connections()

    def _move_selected_up(self):
        node = self.get_selected_node()
        if not node or node.index <= 0:
            return
        idx = node.index
        self._commits[idx - 1], self._commits[idx] = self._commits[idx], self._commits[idx - 1]
        self.rebuild_graph()
        self._nodes[idx - 1].setSelected(True)

    def _move_selected_down(self):
        node = self.get_selected_node()
        if not node or node.index >= len(self._commits) - 1:
            return
        idx = node.index
        self._commits[idx], self._commits[idx + 1] = self._commits[idx + 1], self._commits[idx]
        self.rebuild_graph()
        self._nodes[idx + 1].setSelected(True)

    def _reorder_from_drag(self, dragged_node: CommitNodeItem):
        # Sort nodes based on their current Y screen position
        sorted_nodes = sorted(self._nodes, key=lambda n: n.y())
        new_commits = [n.commit for n in sorted_nodes]
        if new_commits != self._commits:
            self._commits = new_commits
            self.rebuild_graph()
