from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QFileDialog, QMessageBox, QPushButton,
    QLabel, QVBoxLayout, QHBoxLayout, QTableView, QHeaderView
)
from PyQt6.QtGui import QIcon, QStandardItemModel, QStandardItem
from PyQt6.QtCore import Qt
import pandas as pd
from core.engine import Engine
from core.reporting import export_pdf, export_csv, export_excel
from core.config_loader import load_app_cfg

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        cfg = load_app_cfg()
        self.setWindowTitle(cfg.title)
        try:
            self.setWindowIcon(QIcon('assets/app.ico'))  # optional on mac
        except Exception:
            pass
        self.resize(1100, 700)

        self.engine = Engine()
        self.df = None
        self.result = None
        self.threshold = float(cfg.pass_threshold)

        self.lblTitle = QLabel(cfg.title)
        self.lblTitle.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.lblStatus = QLabel("Open a CSV to begin.")

        self.btnOpen = QPushButton("Open CSV…")
        self.btnRun = QPushButton("Run Validation")
        self.btnExportPDF = QPushButton("Export PDF")
        self.btnExportCSV = QPushButton("Export CSV")
        self.btnExportXLSX = QPushButton("Export Excel")

        for b in (self.btnRun, self.btnExportPDF, self.btnExportCSV, self.btnExportXLSX):
            b.setEnabled(False)

        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        top = QHBoxLayout()
        top.addWidget(self.btnOpen)
        top.addWidget(self.btnRun)
        top.addStretch(1)
        top.addWidget(self.btnExportPDF)
        top.addWidget(self.btnExportCSV)
        top.addWidget(self.btnExportXLSX)

        layout = QVBoxLayout()
        layout.addWidget(self.lblTitle)
        layout.addLayout(top)
        layout.addWidget(self.lblStatus)
        layout.addWidget(self.table)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # signals
        self.btnOpen.clicked.connect(self.open_csv)
        self.btnRun.clicked.connect(self.run_validation)
        self.btnExportPDF.clicked.connect(self.do_export_pdf)
        self.btnExportCSV.clicked.connect(self.do_export_csv)
        self.btnExportXLSX.clicked.connect(self.do_export_xlsx)

    def open_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV Files (*.csv)")
        if not path:
            return
        try:
            self.df = pd.read_csv(path)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load CSV: {e}")
            return
        self.lblStatus.setText(f"Loaded {path} — {len(self.df)} rows × {len(self.df.columns)} cols")
        self.table.setModel(self._df_to_model(self.df.head(1000)))
        self.btnRun.setEnabled(True)

    def run_validation(self):
        if self.df is None:
            return
        self.result = self.engine.validate(self.df)
        overall = self.result.file_pass and (self.result.pass_rate >= self.threshold)
        status = (
            f"Row pass rate: {self.result.pass_rate*100:.1f}% | "
            f"File checks: {'PASS' if self.result.file_pass else 'FAIL'} | "
            f"OVERALL: {'PASS' if overall else 'FAIL'}"
        )
        if self.result.file_reasons:
            status += " | Reasons: " + "; ".join(self.result.file_reasons[:3])
        self.lblStatus.setText(status)
        self.table.setModel(self._df_to_model(self.result.df_result.head(100000)))
        self.btnExportPDF.setEnabled(True)
        self.btnExportCSV.setEnabled(True)
        self.btnExportXLSX.setEnabled(True)

    def do_export_pdf(self):
        if not self.result:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "Report.pdf", "PDF (*.pdf)")
        if path:
            try:
                export_pdf(self.result.df_result, self.result.pass_rate, self.result.file_pass, path)
                QMessageBox.information(self, "Saved", f"PDF saved to: {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def do_export_csv(self):
        if not self.result:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", "RowResults.csv", "CSV (*.csv)")
        if path:
            try:
                export_csv(self.result.df_result, path)
                QMessageBox.information(self, "Saved", f"CSV saved to: {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def do_export_xlsx(self):
        if not self.result:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Excel", "RowResults.xlsx", "Excel (*.xlsx)")
        if path:
            try:
                export_excel(self.result.df_result, path)
                QMessageBox.information(self, "Saved", f"Excel saved to: {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def _df_to_model(self, df: pd.DataFrame):
        model = QStandardItemModel()
        model.setColumnCount(len(df.columns))
        model.setRowCount(len(df))
        model.setHorizontalHeaderLabels([str(c) for c in df.columns])
        for r, (_, row) in enumerate(df.iterrows()):
            for c, col in enumerate(df.columns):
                text = "" if pd.isna(row[col]) else str(row[col])
                item = QStandardItem(text)
                if col == '__row_pass__':
                    ok = str(row[col]).lower() in ('true', '1')
                    item.setForeground(Qt.GlobalColor.darkGreen if ok else Qt.GlobalColor.red)
                model.setItem(r, c, item)
        return model
