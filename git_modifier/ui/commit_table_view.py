from PySide6 import QtCore, QtGui, QtWidgets
from typing import List, Optional
from git_modifier.core.models import Commit, CommitAction


class CommitTableModel(QtCore.QAbstractTableModel):
    COLUMNS = ["SHA", "Action", "Author", "Date", "Summary"]

    def __init__(self, commits: List[Commit] = None, parent=None):
        super().__init__(parent)
        self._commits: List[Commit] = commits or []

    def rowCount(self, parent=QtCore.QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._commits)

    def columnCount(self, parent=QtCore.QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section: int, orientation: QtCore.Qt.Orientation, role: int = QtCore.Qt.DisplayRole):
        if role == QtCore.Qt.DisplayRole and orientation == QtCore.Qt.Horizontal:
            return self.COLUMNS[section]
        return None

    def data(self, index: QtCore.QModelIndex, role: int = QtCore.Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._commits)):
            return None

        commit = self._commits[index.row()]
        col = index.column()

        if role in (QtCore.Qt.DisplayRole, QtCore.Qt.EditRole):
            if col == 0:
                return commit.short_sha
            elif col == 1:
                return commit.action.value
            elif col == 2:
                return commit.author
            elif col == 3:
                return commit.date
            elif col == 4:
                return commit.effective_summary
        elif role == QtCore.Qt.BackgroundRole:
            if commit.action == CommitAction.DROP:
                return QtGui.QColor("#4a1f1f")
            elif commit.action in (CommitAction.SQUASH, CommitAction.FIXUP):
                return QtGui.QColor("#2c3e50")
            elif commit.action == CommitAction.REWORD:
                return QtGui.QColor("#1f3a4b")
        elif role == QtCore.Qt.ForegroundRole:
            if commit.action == CommitAction.DROP:
                return QtGui.QColor("#ff8888")

        return None

    def flags(self, index: QtCore.QModelIndex) -> QtCore.Qt.ItemFlags:
        if not index.isValid():
            return QtCore.Qt.NoItemFlags

        flags = QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled
        if index.column() in (1, 4):  # Action or Summary
            flags |= QtCore.Qt.ItemIsEditable
        return flags

    def setData(self, index: QtCore.QModelIndex, value, role: int = QtCore.Qt.EditRole) -> bool:
        if not index.isValid() or role != QtCore.Qt.EditRole:
            return False

        commit = self._commits[index.row()]
        col = index.column()

        if col == 1:
            try:
                commit.action = CommitAction(value)
                self.dataChanged.emit(index, index, [QtCore.Qt.DisplayRole, QtCore.Qt.BackgroundRole])
                return True
            except ValueError:
                return False
        elif col == 4:
            commit.new_summary = str(value)
            if commit.action == CommitAction.PICK:
                commit.action = CommitAction.REWORD
            self.dataChanged.emit(index, index, [QtCore.Qt.DisplayRole])
            return True

        return False

    def set_commits(self, commits: List[Commit]):
        self.beginResetModel()
        self._commits = commits
        self.endResetModel()

    def get_commits(self) -> List[Commit]:
        return self._commits

    def move_up(self, row: int) -> bool:
        if row <= 0 or row >= len(self._commits):
            return False
        self.beginMoveRows(QtCore.QModelIndex(), row, row, QtCore.QModelIndex(), row - 1)
        self._commits[row - 1], self._commits[row] = self._commits[row], self._commits[row - 1]
        self.endMoveRows()
        return True

    def move_down(self, row: int) -> bool:
        if row < 0 or row >= len(self._commits) - 1:
            return False
        self.beginMoveRows(QtCore.QModelIndex(), row + 1, row + 1, QtCore.QModelIndex(), row)
        self._commits[row], self._commits[row + 1] = self._commits[row + 1], self._commits[row]
        self.endMoveRows()
        return True


class ActionComboBoxDelegate(QtWidgets.QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        combo = QtWidgets.QComboBox(parent)
        for act in CommitAction:
            combo.addItem(act.value, act)
        return combo

    def setEditorData(self, editor: QtWidgets.QComboBox, index: QtCore.QModelIndex):
        val = index.model().data(index, QtCore.Qt.EditRole)
        idx = editor.findText(val)
        if idx >= 0:
            editor.setCurrentIndex(idx)

    def setModelData(self, editor: QtWidgets.QComboBox, model, index: QtCore.QModelIndex):
        model.setData(index, editor.currentText(), QtCore.Qt.EditRole)


class CommitTableView(QtWidgets.QWidget):
    commit_selected = QtCore.Signal(object)  # Emits selected Commit object

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar controls for reordering & quick actions
        btn_layout = QtWidgets.QHBoxLayout()
        self.btn_move_up = QtWidgets.QPushButton("▲ Move Up")
        self.btn_move_down = QtWidgets.QPushButton("▼ Move Down")
        self.btn_move_up.clicked.connect(self._on_move_up)
        self.btn_move_down.clicked.connect(self._on_move_down)

        self.btn_pick = QtWidgets.QPushButton("Pick")
        self.btn_reword = QtWidgets.QPushButton("Reword")
        self.btn_squash = QtWidgets.QPushButton("Squash")
        self.btn_fixup = QtWidgets.QPushButton("Fixup")
        self.btn_drop = QtWidgets.QPushButton("Drop")

        self.btn_pick.clicked.connect(lambda: self._set_selected_action(CommitAction.PICK))
        self.btn_reword.clicked.connect(lambda: self._set_selected_action(CommitAction.REWORD))
        self.btn_squash.clicked.connect(lambda: self._set_selected_action(CommitAction.SQUASH))
        self.btn_fixup.clicked.connect(lambda: self._set_selected_action(CommitAction.FIXUP))
        self.btn_drop.clicked.connect(lambda: self._set_selected_action(CommitAction.DROP))

        btn_layout.addWidget(self.btn_move_up)
        btn_layout.addWidget(self.btn_move_down)
        btn_layout.addSpacing(15)
        btn_layout.addWidget(self.btn_pick)
        btn_layout.addWidget(self.btn_reword)
        btn_layout.addWidget(self.btn_squash)
        btn_layout.addWidget(self.btn_fixup)
        btn_layout.addWidget(self.btn_drop)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        # Table View
        self.table_view = QtWidgets.QTableView()
        self.model = CommitTableModel()
        self.table_view.setModel(self.model)
        self.table_view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table_view.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.table_view.setItemDelegateForColumn(1, ActionComboBoxDelegate(self.table_view))

        header = self.table_view.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QtWidgets.QHeaderView.Stretch)

        self.table_view.selectionModel().selectionChanged.connect(self._on_selection_changed)

        layout.addWidget(self.table_view)

    def set_commits(self, commits: List[Commit]):
        self.model.set_commits(commits)
        if commits:
            self.table_view.selectRow(0)

    def get_commits(self) -> List[Commit]:
        return self.model.get_commits()

    def get_selected_commit(self) -> Optional[Commit]:
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return None
        row = indexes[0].row()
        return self.model.get_commits()[row]

    def _on_selection_changed(self, selected, deselected):
        commit = self.get_selected_commit()
        if commit:
            self.commit_selected.emit(commit)

    def _on_move_up(self):
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        if self.model.move_up(row):
            self.table_view.selectRow(row - 1)

    def _on_move_down(self):
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        if self.model.move_down(row):
            self.table_view.selectRow(row + 1)

    def _set_selected_action(self, action: CommitAction):
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        model_idx = self.model.index(row, 1)
        self.model.setData(model_idx, action.value, QtCore.Qt.EditRole)
