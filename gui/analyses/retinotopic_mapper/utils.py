import numpy as np
import pandas as pd
import numpy.typing as npt


from gui.analyses.errors.errors import FlawedRetinotopicDataAcquisitionError


class RetinotopicMapsUtils:

    @staticmethod
    def files_wfield_stimuli_alignment(
            wfield: tuple[str, str, str],
            stimuli: pd.api.typing.DataFrameGroupBy
    ) -> list[int, str, tuple, pd.DataFrame]:
        """
        Align wide-field (wfield) data paths with corresponding stimulus data.

        This function takes tuples of file paths for wide-field data and groups of stimulus data,
        aligns them based on their identifiers, and returns a list of tuples containing the aligned data.
        It ensures that each wide-field data set is correctly paired with its corresponding stimulus data set.

        Parameters
        ----------
        wfield : tuple[str, str, str]
            A tuple containing file paths for wide-field data. Each element in the tuple represents a different
            data type or condition within the wide-field data.
        stimuli : pd.api.typing.DataFrameGroupBy
            A pandas groupby object containing stimulus data. Each group is assumed to be associated with a unique
            stimulus identifier.

        Returns
        -------
        list[tuple[int, str, tuple[str, str, str], pd.DataFrame]]
            A list of tuples, where each tuple contains:
            - An integer representing the identifier of the aligned data sets.
            - A tuple of strings representing file paths for the wide-field data.
            - A pandas DataFrame representing the corresponding stimulus data.

        Raises
        ------
        FlawedRetinotopicDataAcquisitionError
            If there is a mismatch in the identifiers between the wide-field data and the stimulus data, indicating
            a potential flaw in data acquisition or alignment.
        """

        zipped: list[tuple[tuple[str, str, str], tuple[int, pd.DataFrame]]] = list(zip(wfield, stimuli))

        wfield_id: int
        stimulus_id: int
        wfield_path: tuple
        stimulus_data: tuple

        to_return: list[int, str, tuple, pd.DataFrame] = []
        for (wfield_id, wfield_path), (stimulus_id, stimulus_data) in zipped:
            if wfield_id != stimulus_id:
                raise FlawedRetinotopicDataAcquisitionError
            else:
                to_return.append((wfield_id, stimulus_data['direction'].iat[0], wfield_path, stimulus_data))

        return to_return

    @staticmethod
    def prepare_time_alignment(
            stack_in: list[tuple[int, str, npt.NDArray, pd.DataFrame]]
    ) -> tuple[np.int32, np.int32]:

        directions = {
            'horizontal': ['left2right', 'right2left'],
            'vertical': ['top2bottom', 'bottom2top']
        }

        vertical = directions['vertical']
        horizontal = directions['horizontal']
        stack_time_aligned_all = {}
        minimum: dict = {}
        for key, item in stack_in.items():
            ci_arr: list[npt.NDArray] = list(map(lambda x: x[0], item))  # calcium imaging array
            time_arr: list[npt.NDArray] = list(map(lambda x: x[2], item))  # time array

            preframe_length_min: np.int32 = np.min(list(map(lambda x: np.sum(np.invert(x)), time_arr)))
            starts: list[np.int32] = list(map(lambda x: np.sum(np.invert(x))-preframe_length_min, time_arr))

            onset_aligned: list[npt.NDArray] = [trial[:, :, starts[i]:] for i, trial in enumerate(ci_arr)]

            min_length: np.int32 = np.min([trial.shape[2] for trial in onset_aligned])

            minimum[key] = min_length

            stack_cut: list[npt.NDArray[np.float16]] = [trial[:, :, :min_length] for trial in onset_aligned]
            stack_time_aligned: npt.NDArray[np.float16] = np.stack(stack_cut, axis=3)
            stack_time_aligned_all[key] = stack_time_aligned

        min_hor: np.int32 = np.min([item for key, item in minimum.items() if key in horizontal])
        min_ver: np.int32 = np.min([item for key, item in minimum.items() if key in vertical])

        for key,val in  stack_time_aligned_all.items():
            if key in horizontal:
                shorted_trial_length_two_conditions=min_hor
            else:
                shorted_trial_length_two_conditions = min_ver

            stack_time_aligned_all[key] = stack_time_aligned_all[key][:, :,:shorted_trial_length_two_conditions, :]



        return min_hor, min_ver, stack_time_aligned_all

    @staticmethod
    def group_by_direction(
            stack_in: list[tuple[int, str, npt.NDArray, pd.DataFrame]]
    ) -> dict[str, list[tuple[npt.NDArray, pd.DataFrame]]]:
        """
        Groups elements from a list of tuples based on a specific direction (indicated by the string in each tuple).

        Parameters
        ----------
        stack_in : list[tuple[int, str, npt.NDArray, pd.DataFrame]]
            A list of tuples, where each tuple consists of:
            - An integer: the identifier
            - A string representing the direction of the bar
            - A numpy array: the data processed
            - A pandas DataFrame: stimuli information

        Returns
        -------
        dict[str, list[tuple[npt.NDArray, pd.DataFrame]]]
            A dictionary where each key is a unique direction (string) from `stack_in`.
            The value for each key is a list of tuples, each containing:
            - A numpy array contaning the processed stack data
            - A pandas DataFrame containing the stimuli's information
            Corresponding to the tuples in `stack_in` that have the same direction as the key.

        Notes
        -----
        - The function assumes that each tuple in `stack_in` has exactly four elements in the order: int, str, numpy array,
            pandas DataFrame.
        - The direction string is case-sensitive.
        - If `stack_in` is empty or contains no matching direction, the function returns an empty dictionary.

        """

        keys: set[str] = set([x[1] for x in stack_in])

        grouped_by_direction: dict = {}
        for key in keys:
            grouped_by_direction[key] = [(x[2], x[3], x[4]) for x in stack_in if x[1] == key]

        return grouped_by_direction
