import os

import cv2
import numpy as np
import numpy.typing as npt

from . import Monitor, Indicator, KSstim


class RetinotopicStimulusGeneration:
    code_per_direction: dict[str, str] = {
        "left2right": "L2R",
        "right2left": "R2L",
        "top2bottom": "U2B",
        "bottom2top": "B2U",
    }

    def __init__(
            self,
            save_directory: str,
            target_frame_rate: int,
            flicker_frequency: float,
            speed: float,
            distance_from_monitor,
            monitor_resolution_y,
            monitor_resolution_x,
            monitor_width,
            monitor_height,
            downsample_rate,
            square_size,
            bar_short_edge,
            baseline_duration,
            camera_sampling_rate,
            directions,
    ):

        self.save_directory = save_directory

        self.target_frame_rate = target_frame_rate/2

        flicker_frame: float = self.target_frame_rate / flicker_frequency
        self.flicker_frame: int = int(np.rint(flicker_frame))

        self.speed = speed

        self.square_size = square_size
        self.bar_short_edge = bar_short_edge
        self.step_width = speed / self.target_frame_rate

        recoded_directions: list[str] = []
        for direction in directions:
            recoded_directions.append(self.code_per_direction[direction])

        self.baseline_duration = baseline_duration/2 # (dual channel recording, thus divided by 2. in the final video
        # of the stimulus, the length of the baseline duration will be half of what specified baseline_duration)
        self.camera_sampling_rate = camera_sampling_rate/2 # see self.baseline_duration comment

        self.directions = recoded_directions

        self.distance_from_monitor = distance_from_monitor
        self.monitor_resolution = [monitor_resolution_y, monitor_resolution_x]
        self.monitor_dimensions = dict(width=monitor_width, height=monitor_height)
        self.downsample_rate = downsample_rate

    def generate_retinotopic_map(self, direction_length: list):

        n_frames_baseline = np.int32(np.ceil(self.baseline_duration*(self.camera_sampling_rate)))

        stimuli: list = []
        for direction, length_key, in zip(self.directions, direction_length):

            length = direction_length[length_key]

            elength = np.int32(np.floor(length-n_frames_baseline))  # effective length

            step_width = self.speed / self.target_frame_rate
            stimulus = self._generate_stimulus(step_width, direction)
            if stimulus.shape[0] > elength:
                step_width = (self.speed / self.target_frame_rate) * (stimulus.shape[0] / elength)
                stimulus = self._generate_stimulus(step_width, direction)
            elif stimulus.shape[0] < elength:
                step_width = step_width * (elength / stimulus.shape[0])
                stimulus = self._generate_stimulus(step_width, direction)
            else:
                pass

            baseline_frames = np.zeros((n_frames_baseline, stimulus.shape[1], stimulus.shape[2]))

            stimulus = np.concatenate((baseline_frames, stimulus))

            stimuli.append(stimulus)

        stimuli: npt.NDArray = np.concatenate(stimuli, axis=0)

        self._save_video(stimuli)

    def _generate_stimulus(
            self,
            step_width: float,
            direction: str
    ):

        monitor = Monitor(
            dis=self.distance_from_monitor,
            resolution=self.monitor_resolution,
            mon_width_cm=self.monitor_dimensions['width'],
            mon_height_cm=self.monitor_dimensions['height'],
            center_coordinates=(0, 0),
            refresh_rate=self.target_frame_rate,
            downsample_rate=self.downsample_rate,
        )

        indicator = Indicator(
            monitor=monitor,
            width_cm=0.1,
            height_cm=0.1,
            position="northeast",
            is_sync=True,
            freq=1,
        )

        stimulus = KSstim(
            coordinate="degree",
            direction=direction,
            monitor=monitor,
            indicator=indicator,
            pregap_dur=0,
            postgap_dur=0,
            square_size=self.square_size,
            sweep_width=self.bar_short_edge,
            flicker_frame=self.flicker_frame,
            step_width=step_width,
        ).generate_movie()

        return stimulus[0]

    def _save_video(self, to_output: npt.NDArray):
        to_output = (to_output * 255).astype(np.uint8)

        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(
            os.path.join(self.save_directory, r'retinotopic_stimulus.avi'),
            fourcc,
            self.target_frame_rate,
            (to_output.shape[2], to_output.shape[1])
        )

        for frame in to_output:
            out.write(cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))

        out.release()
