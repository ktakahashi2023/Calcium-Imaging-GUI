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
            sweep_width,
            directions,
    ):

        self.save_directory = save_directory

        target_frame_rate = target_frame_rate/2

        flicker_frame: float = target_frame_rate / flicker_frequency
        self.flicker_frame: int = int(np.rint(flicker_frame))

        self.step_width = speed / target_frame_rate

        self.square_size = square_size
        self.sweep_width = sweep_width

        recoded_directions: list[str] = []
        for direction in directions:
            directions.append(self.code_per_direction[direction])

        self.directions = recoded_directions

        self.monitor = Monitor(
            dis=distance_from_monitor,
            resolution=[monitor_resolution_y, monitor_resolution_x],
            mon_width_cm=monitor_width,
            mon_height_cm=monitor_height,
            center_coordinates=(0, 0),
            refresh_rate=target_frame_rate,
            downsample_rate=downsample_rate,
        )

        self.indicator = Indicator(
            monitor=self.monitor,
            width_cm=1,
            height_cm=1,
            position="northeast",
            is_sync=True,
            freq=1,
        )

    def generate_retinotopic_map(self):

        stimuli: list = []
        for direction in self.directions:
            stimulus = KSstim(
                coordinate="degree",
                direction=direction,
                monitor=self.monitor,
                indicator=self.indicator,
                pregap_dur=0,
                postgap_dur=0,
                square_size=self.square_size,
                sweep_width=self.step_width,
                flicker_frame=self.flicker_frame,
                step_width=self.step_width,
            ).generate_movie()
            stimuli.append(stimulus)

        stimuli: npt.NDArray = np.concatenate(list(map(lambda x: x[0], stimuli)), axis=0)
        self.save_video(stimuli)

    def save_video(self, stimuli: npt.NDArray):
        breakpoint()
        return None
