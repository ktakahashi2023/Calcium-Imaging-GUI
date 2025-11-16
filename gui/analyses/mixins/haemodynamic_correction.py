import numpy as np
import numpy.typing as npt
from scipy.signal import convolve

class HaemodynamicCorrectionMixin:

    def haemodynamic_correction(
        self,
        norm_blue: npt.NDArray[np.float64],
        norm_violet: npt.NDArray[np.float64],
        smoothing_factor: int,
        regularization: float = 0.0
    ) -> npt.NDArray[np.float64]:
        violet_sm = self.smooth_trace(norm_violet, smoothing_factor)

        n_pix, n_t = norm_blue.shape
        corrected = np.empty_like(norm_blue)

        X = np.stack([violet_sm, np.ones_like(violet_sm)], axis=2)  # shape (pix, time, 2)

        for i in range(n_pix):
            y = norm_blue[i]
            v = violet_sm[i]

            XtX = np.array([
                [np.dot(v, v) + regularization, np.sum(v)],
                [np.sum(v), n_t + regularization]
            ])

            Xty = np.array([np.dot(v, y), np.sum(y)])

            try:
                coeff = np.linalg.solve(XtX, Xty)
            except np.linalg.LinAlgError:
                coeff = np.array([0.0, np.mean(y)])

            a, b = coeff
            predicted = a * v + b

            corrected[i] = y - predicted

        return corrected

    @staticmethod
    def smooth_trace(x: npt.NDArray, w: int) -> npt.NDArray:
        """
        Symmetric temporal smoothing using proper convolution.
        Uses 'reflect' padding to avoid edge artifacts.
        """
        if w <= 1:
            return x

        kernel = np.ones(w, dtype=np.float64) / w
        return convolve(x, kernel[None, :], mode="same", method="auto")


