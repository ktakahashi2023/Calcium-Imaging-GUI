from PyQt6.QtWidgets import QProgressDialog, QApplication


class AnalysisProgressDialog(QProgressDialog):
    def __init__(self, parent, window_title):
        super().__init__("Analyzing...", "Stop", 0, 100, parent)
        self.setModal(True)
        self.setValue(0)
        self.setWindowTitle(window_title)

    def update_progress(self, current_step, total_steps):
        progress_percentage = int((current_step / total_steps) * 100)
        self.setValue(progress_percentage)
        QApplication.processEvents()
        return not self.wasCanceled()
