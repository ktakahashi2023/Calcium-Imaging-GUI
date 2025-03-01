from PyQt6.QtWidgets import QFileDialog
from .anatomy_image_handler import AnatomyProjectionHandler


class PublicationVideoExporter(AnatomyProjectionHandler):
    def export_publication_video(self):

        anatomy_pixmap, anatomy_qt, anatomy_cv2 = self._import_anatomy()

        return anatomy_pixmap

    def _import_anatomy(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Image Files (*.jpg)")
        if file_name:
             return self.import_anatomical_image(file_name, return_all=True)
