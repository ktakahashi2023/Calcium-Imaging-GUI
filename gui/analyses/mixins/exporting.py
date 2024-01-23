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

        maxmov = np.nanpercentile(to_save[::max(1, len(to_save) // 100)], 99.75)

        minmov = np.nanpercentile(to_save[::max(1, len(to_save) // 100)], 1)

        data = 255 * (to_save - minmov) / (maxmov - minmov)
        np.clip(data, 0, 255, data)
        data = data.astype(np.uint8)

        try:
            fourcc = cv2.FOURCC('I', 'Y', 'U', 'V')
        except AttributeError:
            fourcc = cv2.VideoWriter_fourcc(*'IYUV')

        out = cv2.VideoWriter(save_path, fourcc, camera_sampling_rate, (data.shape[2], data.shape[1]), isColor=True)
        for d in data:
            out.write(cv2.cvtColor(d, cv2.COLOR_GRAY2BGR))

        out.release()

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
