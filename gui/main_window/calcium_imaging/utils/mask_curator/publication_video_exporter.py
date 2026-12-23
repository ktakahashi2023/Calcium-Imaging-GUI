import os
import cv2
import numpy as np
from pathlib import PurePath
from PyQt6.QtWidgets import QFileDialog
from .anatomy_image_handler import AnatomyProjectionHandler


class PublicationVideoExporter(AnatomyProjectionHandler):
    def export_publication_video(self):

        anatomy = self._import_anatomy()
        if anatomy is None:
            return None
        anatomy_pixmap, anatomy_qt, anatomy_cv2 = anatomy

        colormap = self._import_colormap()
        if colormap is None:
            return None
        colormap_cap, name = colormap

        fps = colormap_cap.get(cv2.CAP_PROP_FPS)
        width = int(colormap_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(colormap_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out_path = os.path.join(self.save_directory, f"anatomy_colormap_{name.split('_')[-1].replace('.avi', '')}.avi")
        out = cv2.VideoWriter(
            out_path,
            fourcc,
            fps,
            (width, height)
        )

        anatomy_cv2 = cv2.resize(anatomy_cv2, (width, height))

        width = np.int32(np.ceil(width * 0.07))
        height = np.int32(np.ceil(height * 0.15))

        while colormap_cap.isOpened():
            ret, frame = colormap_cap.read()

            if not ret:
                break
            else:
                colormap = frame[5: height + 5, 5: width + 5, :]
                frame = cv2.convertScaleAbs(frame, alpha=0.5, beta=0)
                blended = cv2.addWeighted(anatomy_cv2, 0.8, frame, 0.8, 0)
                blended[5: height + 5, 5: width + 5, :] = colormap
                out.write(blended)

        out.release()

        return anatomy_pixmap

    def _import_anatomy(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Image Files (*.jpg)")
        if file_name:
             return self.import_anatomical_image(file_name, return_all=True)

    def _import_colormap(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Video", "", "AVI Files (*.avi)")

        if file_name:
            cap = cv2.VideoCapture(file_name)
            return cap, PurePath(file_name).name
