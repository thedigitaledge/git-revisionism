from PySide6 import QtCore, QtGui, QtWidgets
from typing import Optional
from git_modifier.core.models import Commit, CommitAction


class CommitDetailView(QtWidgets.QWidget):
    commit_updated = QtCore.Signal(object)  # Emits modified Commit object

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_commit: Optional[Commit] = None
        self._init_ui()

    def _init_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        # Commit metadata display
        meta_layout = QtWidgets.QFormLayout()
        self.lbl_sha = QtWidgets.QLabel("-")
        self.lbl_author = QtWidgets.QLabel("-")
        self.lbl_date = QtWidgets.QLabel("-")

        meta_layout.addRow("SHA:", self.lbl_sha)
        meta_layout.addRow("Author:", self.lbl_author)
        meta_layout.addRow("Date:", self.lbl_date)

        layout.addLayout(meta_layout)

        # Message editor
        msg_group = QtWidgets.QGroupBox("Commit Message Editor")
        msg_layout = QtWidgets.QVBoxLayout(msg_group)

        self.txt_summary = QtWidgets.QLineEdit()
        self.txt_summary.setPlaceholderText("Commit summary / subject")
        self.txt_summary.textChanged.connect(self._on_message_changed)

        self.txt_body = QtWidgets.QTextEdit()
        self.txt_body.setPlaceholderText("Detailed commit body...")
        self.txt_body.textChanged.connect(self._on_message_changed)

        msg_layout.addWidget(QtWidgets.QLabel("Summary:"))
        msg_layout.addWidget(self.txt_summary)
        msg_layout.addWidget(QtWidgets.QLabel("Body:"))
        msg_layout.addWidget(self.txt_body)

        layout.addWidget(msg_group)

        # Tab Widget for Diff View
        tab_widget = QtWidgets.QTabWidget()
        self.txt_diff = QtWidgets.QPlainTextEdit()
        self.txt_diff.setReadOnly(True)

        font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        self.txt_diff.setFont(font)

        tab_widget.addTab(self.txt_diff, "Commit Diff")
        layout.addWidget(tab_widget, stretch=1)

    def set_commit(self, commit: Optional[Commit], diff_text: str = ""):
        self._current_commit = commit
        if not commit:
            self.lbl_sha.setText("-")
            self.lbl_author.setText("-")
            self.lbl_date.setText("-")
            self.txt_summary.blockSignals(True)
            self.txt_body.blockSignals(True)
            self.txt_summary.clear()
            self.txt_body.clear()
            self.txt_summary.blockSignals(False)
            self.txt_body.blockSignals(False)
            self.txt_diff.clear()
            return

        self.lbl_sha.setText(commit.sha)
        self.lbl_author.setText(commit.author)
        self.lbl_date.setText(commit.date)

        self.txt_summary.blockSignals(True)
        self.txt_body.blockSignals(True)
        self.txt_summary.setText(commit.effective_summary)
        self.txt_body.setText(commit.effective_body)
        self.txt_summary.blockSignals(False)
        self.txt_body.blockSignals(False)

        self.txt_diff.setPlainText(diff_text)

    def _on_message_changed(self):
        if not self._current_commit:
            return

        new_summary = self.txt_summary.text()
        new_body = self.txt_body.toPlainText()

        self._current_commit.new_summary = new_summary
        self._current_commit.new_body = new_body
        if self._current_commit.action == CommitAction.PICK:
            self._current_commit.action = CommitAction.REWORD

        self.commit_updated.emit(self._current_commit)
