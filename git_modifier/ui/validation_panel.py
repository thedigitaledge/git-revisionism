from PySide6 import QtCore, QtGui, QtWidgets
from typing import List, Callable
from git_modifier.core.models import Commit, ValidationResult


class ValidationPanel(QtWidgets.QWidget):
    start_validation = QtCore.Signal(str)  # Emits command string to run

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        # Config header
        cmd_layout = QtWidgets.QHBoxLayout()
        cmd_layout.addWidget(QtWidgets.QLabel("Validation Command:"))

        self.cmb_presets = QtWidgets.QComboBox()
        self.cmb_presets.addItems([
            "pytest",
            "python3 -m unittest",
            "npm test",
            "cargo test",
            "make test",
            "Custom..."
        ])
        self.cmb_presets.currentTextChanged.connect(self._on_preset_changed)

        self.txt_command = QtWidgets.QLineEdit("pytest")

        self.btn_run = QtWidgets.QPushButton("▶ Run Validation Across Commits")
        self.btn_run.setStyleSheet("font-weight: bold;")
        self.btn_run.clicked.connect(self._on_run_clicked)

        cmd_layout.addWidget(self.cmb_presets)
        cmd_layout.addWidget(self.txt_command, stretch=1)
        cmd_layout.addWidget(self.btn_run)

        layout.addLayout(cmd_layout)

        # Progress / Status
        self.lbl_status = QtWidgets.QLabel("Status: Ready to run validation.")
        layout.addWidget(self.lbl_status)

        # Results Table
        self.table_results = QtWidgets.QTableWidget(0, 4)
        self.table_results.setHorizontalHeaderLabels(["Commit SHA", "Summary", "Result", "Return Code"])
        self.table_results.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        self.table_results.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table_results.itemSelectionChanged.connect(self._on_result_selected)

        layout.addWidget(self.table_results)

        # Output Log Box
        layout.addWidget(QtWidgets.QLabel("Validation Output Log:"))
        self.txt_output = QtWidgets.QPlainTextEdit()
        self.txt_output.setReadOnly(True)
        font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        self.txt_output.setFont(font)

        layout.addWidget(self.txt_output)

        self._results_map = {}

    def _on_preset_changed(self, text: str):
        if text != "Custom...":
            self.txt_command.setText(text)

    def _on_run_clicked(self):
        cmd = self.txt_command.text().strip()
        if cmd:
            self.lbl_status.setText("Status: Running validation...")
            self.start_validation.emit(cmd)

    def set_results(self, results: List[ValidationResult]):
        self.table_results.setRowCount(0)
        self._results_map.clear()
        self.txt_output.clear()

        passed_count = sum(1 for r in results if r.passed)
        total_count = len(results)

        self.lbl_status.setText(f"Status: Completed validation. {passed_count}/{total_count} commits passed.")

        for row, res in enumerate(results):
            self.table_results.insertRow(row)

            item_sha = QtWidgets.QTableWidgetItem(res.commit_sha[:7])
            item_sum = QtWidgets.QTableWidgetItem(res.commit_summary)
            item_res = QtWidgets.QTableWidgetItem("PASSED" if res.passed else "FAILED")
            item_code = QtWidgets.QTableWidgetItem(str(res.returncode))

            if res.passed:
                item_res.setForeground(QtGui.QColor("green"))
            else:
                item_res.setForeground(QtGui.QColor("red"))

            self.table_results.setItem(row, 0, item_sha)
            self.table_results.setItem(row, 1, item_sum)
            self.table_results.setItem(row, 2, item_res)
            self.table_results.setItem(row, 3, item_code)

            self._results_map[row] = res

        if results:
            self.table_results.selectRow(0)

    def _on_result_selected(self):
        selected = self.table_results.selectedRanges()
        if not selected:
            return
        row = selected[0].topRow()
        res = self._results_map.get(row)
        if res:
            self.txt_output.setPlainText(res.output)
