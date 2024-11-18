import os
from functools import cached_property
from itertools import chain

import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt


class RetinotopicPlots:
    def plot_phase_maps(self):
        """
        Plots and saves the phase and magnitude maps of given directions.

        This method visualizes the phase and magnitude maps stored in the instance variables `magnitude_map` and `phase_map`.
        It generates a figure with subfigures for each direction, each subfigure containing two plots: one for the magnitude
        and one for the phase. The method saves the figure in a specified directory and opens the saved file location.
        """

        power_map: dict[str, npt.NDArray] = self.power_map
        phase_map: dict[str, npt.NDArray] = self.phase_map

        direction_titles: dict[str, str] = self.direction_titles

        fig = plt.figure(layout='constrained', figsize=(16, 6))
        subfigures: chain = chain.from_iterable(fig.subfigures(nrows=2, ncols=2, wspace=0.07))

        for direction, subfig in zip(power_map.keys(), subfigures):

            power_ax, phase_ax = subfig.subplots(nrows=1, ncols=2)

            im = power_ax.imshow(power_map[direction], origin="lower")
            subfig.colorbar(im, ax=power_ax)
            power_ax.axis('off')
            power_ax.set_title("Magnitude map")

            im = phase_ax.imshow(phase_map[direction], cmap="hsv", vmin=-np.pi, vmax=np.pi, origin="lower")
            subfig.colorbar(im, ax=phase_ax)
            phase_ax.axis('off')
            phase_ax.set_title("Phase map")
            subfig.suptitle(direction_titles[direction], fontsize=20)

        fig.savefig(os.path.join(self.directories['save_directory'], 'phase_magnitude_maps.png'), dpi=1000)
        fig.show()

        return None

    def plot_sign_map(self):

        sign_map = self.sign_map

        fig, ax = plt.subplots(
            nrows=1,
            ncols=1,
            figsize=(sign_map.shape[1] / 100, sign_map.shape[0] / 100),
            dpi=100
        )

        ax.imshow(sign_map, cmap="jet", vmin=-1, vmax=1)

        ax.axis('off')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)

        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        save_path = os.path.join(self.directories['save_directory'], 'sign_map.jpg')
        fig.savefig(save_path, dpi=100, bbox_inches='tight', pad_inches=0)

        plt.close(fig)

        return None

    @cached_property
    def direction_titles(self) -> dict[str, str]:
        """
        Generates a dictionary that maps experiment direction titles to their stylized string representations.

        This method iterates over keys of the 'sweep_rate' dictionary in the 'experiment_parameters' attribute.
        Each direction title is modified to include corresponding Unicode arrow symbols and phrase adjustments
        (e.g., replacing '2' with ' to '). The resulting mappings are used to visually represent the
        directions more intuitively.

        Returns
        -------
        dict[str, str]
            A dictionary where keys are original direction titles (e.g., 'left2right') and values are the
            modified, human-readable titles with Unicode arrows (e.g., '\u2192 Left to Right \u2192').
        Notes
        -----
        The method uses Python's match-case statement for pattern matching and substitution.
        The Unicode characters used are:
        - \u2192 for right arrow
        - \u2190 for left arrow
        - \u2191 for up arrow
        - \u2193 for down arrow

        This method relies on 'experiment_parameters.sweep_rate' having specific keys that represent
        directional movements. It's a cached property, so it's computed once and then stored for
        repeated access.
        """
        to_return: dict[str, str] = {}
        for direction in self.acquisition_parameters.sweep_rate.keys():
            modified_direction: str = direction.title().replace("2", " to ")
            match modified_direction:
                case 'Left to Right':
                    modified_direction = '\u2192 Left to Right \u2192'
                case 'Right to Left':
                    modified_direction = '\u2190 Right to Left \u2190'
                case 'Bottom to Top':
                    modified_direction = '\u2191 Bottom to Top \u2191'
                case 'Top to Bottom':
                    modified_direction = '\u2193 Top to Bottom \u2193'
            to_return[direction] = modified_direction

        return to_return
