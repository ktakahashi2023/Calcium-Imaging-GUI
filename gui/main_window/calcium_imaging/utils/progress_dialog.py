from PyQt6.QtWidgets import QProgressDialog, QApplication


class AnalysisProgressDialog(QProgressDialog):
    def __init__(self, parent: object, window_title: str, bar_title: str = 'Analyzing...'):
        super().__init__(bar_title, "Stop", 0, 100, parent)
        self.setModal(True)
        self.setValue(0)
        self.setWindowTitle(window_title)

    def update_progress(self, current_step, total_steps):
        progress_percentage = int((current_step / total_steps) * 100)
        self.setValue(progress_percentage)
        QApplication.processEvents()
        return not self.wasCanceled()
