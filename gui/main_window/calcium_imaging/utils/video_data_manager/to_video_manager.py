import glob as glb
import os
from pathlib import PurePath, Path

from PyQt6.QtWidgets import (
    QFileDialog,
    QMessageBox
)


def to_video_manager(object_to_check, analysis_parent: object, qt_parent: object):
    if isinstance(object_to_check, analysis_parent):
        to_video = object_to_check.directories['save_directory']
        folder_name = Path(to_video).parents[0]
        frame_status_file = os.path.join(
            object_to_check.directories['save_directory'],
            "stimon_info.npy"
        )
    elif isinstance(object_to_check, str) and ('colormap' in object_to_check):
        to_video = object_to_check
        save_directory = Path(to_video).parents[0]
        folder_name = save_directory.parents[0].name
        frame_status_file = os.path.join(
            save_directory,
            "stimon_info.npy"
        )
    else:

        folder = QFileDialog.getExistingDirectory(qt_parent, "Select Calcium Imaging Directory")
        if folder:
            if 'save_directory' in folder:
                save_directory = folder
                folder_name = Path(folder).parents[0]
            else:
                save_directory = os.path.join(folder, "save_directory")
                folder_name = PurePath(folder).stem
            stack_time_aligned_extensions = list(
                map(lambda x: os.path.splitext(x)[-1],
                    glb.glob(os.path.join(save_directory, "stack_time_aligned.*"
                                          )
                             )
                    )
            )
            if len(stack_time_aligned_extensions) == 0:
                QMessageBox.critical(
                    qt_parent,
                    "Error",
                    "You did not run the analyses for this recording."
                    " Please run the analyses and try again."
                )
            else:
                pass

            if not ".avi" in stack_time_aligned_extensions:
                QMessageBox.critical(
                    qt_parent,
                    "Error",
                    "You did not run the analyses or your analyses were corrupted for this recording."
                    " The stack_time_aligned.avi file is missing"
                    " Please run the analyses and try again."
                )
            else:
                pass

            if not ".npy" in stack_time_aligned_extensions:
                QMessageBox.critical(
                    qt_parent,
                    "Error",
                    "You did not run the analyses or your analyses were corrupted for this recording."
                    " The stack_time_aligned.npy file is missing"
                    " Please run the analyses and try again."
                )
            else:
                pass

            to_video = save_directory

            if not os.path.exists(os.path.join(save_directory, "stimon_info.npy")):
                QMessageBox.critical(
                    qt_parent,
                    "Error",
                    "You did not run the analyses or your analyses were corrupted for this recording."
                    " The stimon_info.npy file is missing"
                    " Please run the analyses and try again."
                )
            else:
                frame_status_file = os.path.join(save_directory, "stimon_info.npy")
        else:
            QMessageBox.critical(
                qt_parent,
                "Error",
                "You did not open any folder. Please select a folder and try again."
            )

    return to_video, frame_status_file, folder_name
