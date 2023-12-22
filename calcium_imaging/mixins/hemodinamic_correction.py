import numpy as np
import numpy.typing as npt


class HemodinamicCorrectionMixin:

    def _hemodinamic_correction(
            self,
            norm_blue: npt.NDArray[np.float64],
            smoothed_violet: npt.NDArray[np.float64],
    ) -> npt.NDArray[np.float64]:
        """
        Perform hemodynamic correction on normalized and smoothed fluorescence imaging data.

        This method applies hemodynamic correction to multi-channel fluorescence imaging data using linear regression.
        It computes linear regression coefficients between the normalized 'blue' and smoothed 'violet' channels
        and uses these coefficients to correct the 'blue' channel data for hemodynamic artifacts.

        Parameters
        ----------
        norm_blue : npt.NDArray[np.float64]
            Normalized blue channel fluorescence imaging data, typically a 2D array (space, time).

        smoothed_violet : npt.NDArray[np.float64]
            Smoothed violet channel fluorescence imaging data, matching the dimensions of `norm_blue`.

        Returns
        -------
        npt.NDArray[np.float64]
            The hemodynamically corrected blue channel data, matching the dimensions of `norm_blue`.

        Notes
        ------
        - Linear regression is used to model the relationship between the 'blue' and 'violet' channels.
        - The correction is applied by subtracting the predicted 'blue' channel data (based on the 'violet' channel)
          from the normalized 'blue' channel data.
        """

        to_lstsq: npt.NDArray[np.float64] = np.stack((norm_blue, smoothed_violet, np.ones(norm_blue.shape)),
                                                     axis=2)

        coeffs = []
        for i in range(to_lstsq.shape[0]):
            coeffs.append(np.linalg.lstsq(
                to_lstsq[i, :, 1:],
                to_lstsq[i, :, 0],
                rcond=None
            )[0]
                          )

        linreg_coeffs = np.array(coeffs).reshape(-1, 2)[:, :, np.newaxis]

        linreg_prediction: npt.NDArray[np.float64] = smoothed_violet * linreg_coeffs[:, 0, :] + linreg_coeffs[:, 1, :]
        corrected_data: npt.NDArray[np.float64] = norm_blue - linreg_prediction

        return corrected_data
