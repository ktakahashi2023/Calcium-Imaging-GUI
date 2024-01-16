import os

import cv2
import numpy as np
import numpy.typing as npt
import tifffile
from scipy.io import savemat


class ExportMixin:
    """Mixin for exporting data to various formats."""
    stack_time_aligned: npt.NDArray
    directories: dict[str, str]

    def export_tif_movie(self, path: str | None = None, suppress_open_window: bool = False) -> tuple[str, str]:

        root, save_path = self._save_path_check(path=path, format='tif')

        tifffile.imwrite(
            save_path,
            data=self.stack_time_aligned.transpose([2, 1, 0]),
            dtype=np.int32,
            photometric='minisblack'
        )

        if suppress_open_window is False:
            os.startfile(root)
        else:
            pass

        return root, save_path

    def export_npy_movie(self, path: str | None = None, suppress_open_window: bool = False) -> tuple[str, str]:

        root, save_path = self._save_path_check(path=path, format='npy')

        np.save(save_path, self.stack_time_aligned)

        if suppress_open_window is False:
            os.startfile(root)
        else:
            pass

        return root, save_path

    def export_mat_movie(self, path: str | None = None, suppress_open_window: bool = False) -> tuple[str, str]:

        root, save_path = self._save_path_check(path=path, format='mat')

        savemat(save_path, self.stack_time_aligned)

        if suppress_open_window is False:
            os.startfile(root)
        else:
            pass

        return root, save_path

    def export_avi_movie(
            self,
            path: str | None = None,
            suppress_open_window: bool = False,
            camera_sampling_rate: np.float32 = 30
    ) -> tuple[str, str]:
        root, save_path = self._export_avi_movie(
            to_save=self.stack_time_aligned,
            path=path,
            camera_sampling_rate=camera_sampling_rate
        )

        if suppress_open_window is False:
            os.startfile(root)
        else:
            pass

        return root, save_path

    def _export_avi_movie(
            self,
            to_save: npt.NDArray, path: str | None = None,
            camera_sampling_rate: np.float32 = 30
    ) -> tuple[str, str]:

        root, save_path = self._save_path_check(path=path,  format='avi')

        # fourcc = cv2.VideoWriter_fourcc(*'XVID')
        # out = cv2.VideoWriter(
        #     save_path,
        #     fourcc,
        #     camera_sampling_rate,
        #     (to_save.shape[2], to_save.shape[1])
        # )
        #
        # out.set(cv2.CAP_PROP_FFMPEG_INIT_OUTPUT, 1)
        # out.set(cv2.CAP_PROP_FFMPEG_ANALYZEDURATION, 10000000)  # Adjust the value as needed
        # out.set(cv2.CAP_PROP_FFMPEG_PROBESIZE, 10000000)
        #
        # for idx, frame in enumerate(to_save):
        #     out.write(frame)
        #
        # out.release()

        # movie(to_save).save(save_path, compress=0, to32=True, experimenter='arc-intrepid')

        return root, save_path

    def _save_path_check(self, path: str | None, format: str) -> tuple[str, str]:
        if path is None:
            root = self.directories['save_directory']
            save_path = os.path.join(self.directories['save_directory'], f"stack_time_aligned.{format}")
        else:
            root = os.path.dirname(path)
            save_path = path
            if not save_path.endswith(f".{format}"):
                save_path += f".{format}"
            else:
                pass
        return root, save_path
