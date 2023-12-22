from functools import cached_property

import cv2
import numpy as np
import numpy.typing as npt


class WatershedMixin:
    @cached_property
    def stack_watershed_segmented(self):

        data: npt.NDArray = self.stack_time_aligned

        kernel: npt.NDArray = np.ones((3, 3), np.uint8)

        active_region: list = []

        for i, frame in enumerate(data):
            image_scaled: npt.NDArray = np.clip(frame * 255, 0, 255).astype(np.uint8)

            if len(image_scaled.shape) == 2 or (len(image_scaled.shape) == 3 and image_scaled.shape[2] == 1):
                gray_image: npt.NDArray = image_scaled
            else:
                gray_image: npt.NDArray = cv2.cvtColor(image_scaled, cv2.COLOR_BGR2GRAY)

            thresh: npt.NDArray

            _, thresh = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            opening: npt.NDArray = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=2)

            background_loop: npt.NDArray = cv2.dilate(opening, kernel, iterations=3)

            active_region.append(background_loop)

        active_region: npt.NDArray = np.stack(active_region)

        return active_region
