import numpy as np
import numpy.typing as npt
import pandas as pd


class TimeAlignment:
    directions = {
        'horizontal': ['left2right', 'right2left'],
        'vertical': ['top2bottom', 'bottom2top']
    }

    vertical = directions['vertical']
    horizontal = directions['horizontal']

    def __init__(self):
        pass

    def _time_align(
            self,
            stack_in: list[tuple[int, str, npt.NDArray, pd.DataFrame]]
    ) -> tuple[dict[npt.NDArray], dict[np.int32], dict[npt.NDArray]]:

        minimum: dict = {}
        stimon_info: dict = {}
        stack_time_aligned_all: dict = {}
        for key, item in stack_in.items():

            ci_arr: list[npt.NDArray] = list(map(lambda x: x[0], item))  # calcium imaging array
            time_arr: list[npt.NDArray] = list(map(lambda x: x[2], item))  # time array

            min_length, onset_aligned = self._compute_min_length(ci_arr, time_arr)
            minimum[key] = min_length

            stack_time_aligned_all[key] = self._cut_stack_time_aligned(onset_aligned, min_length)
            stimon_info[key] = self._cut_stimon(time_arr, min_length)

        min_hor: np.int32 = np.min([item for key, item in minimum.items() if key in self.horizontal])
        min_ver: np.int32 = np.min([item for key, item in minimum.items() if key in self.vertical])

        direction_dur: dict = {}
        trial_averaged: dict = {}
        for key, val in stack_time_aligned_all.items():
            if key in self.horizontal:
                dur = min_hor
            else:
                dur = min_ver

            to_avg = stack_time_aligned_all[key][:, :, :dur, :]

            trial_averaged[key] = np.transpose(to_avg.mean(axis=3), (2, 0, 1))

            direction_dur[key] = dur

        return trial_averaged, direction_dur, stimon_info

    @staticmethod
    def _compute_min_length(ci_arr, time_arr):
        preframe_length_min: np.int32 = np.min(list(map(lambda x: np.sum(np.invert(x)), time_arr)))
        starts: list[np.int32] = list(map(lambda x: np.sum(np.invert(x)) - preframe_length_min, time_arr))

        onset_aligned: list[npt.NDArray] = [trial[:, :, starts[i]:] for i, trial in enumerate(ci_arr)]

        min_length: np.int32 = np.min([trial.shape[2] for trial in onset_aligned])

        return min_length, onset_aligned

    @staticmethod
    def _cut_stimon(time_arr_in: npt.NDArray, min_length: np.int32) -> npt.NDArray[np.uint8]:
        stimon: list[npt.NDArray[np.float64]] = [trial[:min_length] for trial in time_arr_in]
        stimon: npt.NDArray[np.float64] = np.stack(stimon, axis=0)
        stimon = np.ceil(np.mean(stimon, axis=0)).astype(np.uint8)
        return stimon

    @staticmethod
    def _cut_stack_time_aligned(onset_aligned_in: list[npt.NDArray], min_length: np.int32):
        stack_cut: list[npt.NDArray[np.float16]] = [trial[:, :, :min_length] for trial in onset_aligned_in]
        stack_time_aligned: npt.NDArray[np.float16] = np.stack(stack_cut, axis=3)
        return stack_time_aligned