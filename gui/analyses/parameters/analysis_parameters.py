import numpy as np


class MotionCorrectionParameters:
    def __init__(
            self,
            downsample_ratio: np.float32,
            max_shifts: tuple[np.int32, np.int32],
            strides: tuple[np.int32, np.int32],
            overlaps: tuple[np.int32, np.int32],
            pw_rigid: bool,
            max_deviation_rigid: np.int32,
            shifts_opencv: bool,
            border_nan: str,
            elastic: bool
    ):
        self.downsample_ratio: np.float32 = downsample_ratio
        self.max_shifts: tuple[np.int32, np.int32] = max_shifts
        self.strides: tuple[np.int32, np.int32] = strides
        self.overlaps: tuple[np.int32, np.int32] = overlaps
        self.pw_rigid: bool = pw_rigid
        self.max_deviation_rigid: np.int32 = max_deviation_rigid
        self.shifts_opencv: bool = shifts_opencv
        self.border_nan: str = border_nan
        self.elastic: bool = elastic

    def __getattr__(self, name: str):
        if name in self.__dict__:
            return self.__dict__[name]
        else:
            raise AttributeError(f"'StimuliEvents' object has no attribute '{name}'")

    def __setattr__(self, name: str, item: any):
        if hasattr(self, name):
            raise AttributeError(
                "You cannot modify values of attributes in AnalysisParameters. "
                "This was implemented in order to avoid any misuse "
                "of the routine that could lead to producing "
                "invalid results."
            )
        else:
            self.__dict__[name] = item


class GaussianSmoothingParameters:
    def __init__(
            self,
            sigma: np.float32,
            radius: np.int32,
            spatial: bool,
            temporal: bool,
    ):
        self.sigma: np.float32 = sigma
        self.radius: np.int32 = radius
        self.spatial: bool = spatial
        self.temporal: bool = temporal

    def __getattr__(self, name: str):
        if name in self.__dict__:
            return self.__dict__[name]
        else:
            raise AttributeError(f"'StimuliEvents' object has no attribute '{name}'")

    def __setattr__(self, name: str, item: any):
        if hasattr(self, name):
            raise AttributeError(
                "You cannot modify values of attributes in AnalysisParameters. "
                "This was implemented in order to avoid any misuse "
                "of the routine that could lead to producing "
                "invalid results."
            )
        else:
            self.__dict__[name] = item


class AnalysisParameters:
    def __init__(
            self,
            kernel_smoothing_factor: np.int32,
            dark_frames_detection_threshold: np.float32,
            do_motion_correction: bool,
            do_gaussian_smoothing: bool,
            motcor_downsample_ratio: np.float32,
            motcor_max_shifts: tuple[np.int32, np.int32],
            motcor_strides: tuple[np.int32, np.int32],
            motcor_overlaps: tuple[np.int32, np.int32],
            motcor_pw_rigid: bool,
            motcor_max_deviation_rigid: np.int32,
            motcor_shifts_opencv: bool,
            motcor_border_nan: str,
            motcor_elastic: bool,
            smoothing_sigma: np.int32,
            smoothing_radius: np.int32,
            smoothing_temporal: bool,
            smoothing_spatial: bool,
    ):
        """
        Initializes the processing parameters for calcium imaging data analysis, including
        options for motion correction and image smoothing.

        Parameters
        ----------
        kernel_smoothing_factor : np.int32
            The factor used for temporal smoothing during hemodynamic correction.
        dark_frames_detection_threshold : np.float32
            Threshold used to detect and exclude dark frames from the imaging data.
        downsample_ratio : np.float32
            Ratio for downsampling the data in time. Motion is often easier to perceive
            at a lower temporal resolution.
        max_shifts : tuple[np.int32, np.int32]
            Maximum allowed rigid shifts in pixels (x, y) for motion correction.
            This helps in constraining the correction to reasonable motion.
        strides : tuple[np.int32, np.int32]
            Strides for creating new patches in pixels (x, y) during piecewise-rigid motion correction.
        overlaps : tuple[np.int32, np.int32]
            Overlaps between patches in pixels (x, y) during motion correction.
            The size of each patch is defined by `strides + overlaps`.
        pw_rigid : bool
            Flag indicating whether to perform rigid or piecewise-rigid motion correction.
        max_deviation_rigid : np.int32
            Maximum deviation allowed for a patch with respect to rigid shifts. This parameter
            helps in controlling the amount of deformation during motion correction.
        shifts_opencv : bool
            Flag to determine if motion correction should use bicubic interpolation via OpenCV.
            If False, FFT-based interpolation is used.
        border_nan : str
            Method for handling border pixels after motion correction. If set to 'copy', values
            along the boundary are replicated. If set to 'nan', boundary pixels are filled with NaN.

        Notes
        -----
        The initialization sets up the necessary parameters for subsequent image processing
        steps, including hemodynamic correction and motion correction. These parameters
        can significantly impact the quality of the corrected images, so they should be
        carefully chosen based on the specific characteristics of the imaging data.

        """

        self.kernel_smoothing_factor: np.int32 = np.int32(kernel_smoothing_factor)
        self.dark_frames_detection_threshold: np.float32 = dark_frames_detection_threshold

        self.do_motion_correction: bool = do_motion_correction
        self.do_gaussian_smoothing: bool = do_gaussian_smoothing

        self.motion_correction: object = MotionCorrectionParameters(
            downsample_ratio=motcor_downsample_ratio,
            max_shifts=motcor_max_shifts,
            strides=motcor_strides,
            overlaps=motcor_overlaps,
            pw_rigid=motcor_pw_rigid,
            max_deviation_rigid=motcor_max_deviation_rigid,
            shifts_opencv=motcor_shifts_opencv,
            border_nan=motcor_border_nan,
            elastic=motcor_elastic
        )

        self.gaussian_smoothing: object = GaussianSmoothingParameters(
            sigma=smoothing_sigma,
            temporal=smoothing_temporal,
            spatial=smoothing_spatial,
            radius=smoothing_radius,
        )

    def __getattr__(self, name: str):
        if name in self.__dict__:
            return self.__dict__[name]
        else:
            raise AttributeError(f"'StimuliEvents' object has no attribute '{name}'")

    def __setattr__(self, name: str, item: any):
        if hasattr(self, name):
            raise AttributeError(
                "You cannot modify values of attributes in AnalysisParameters. "
                "This was implemented in order to avoid any misuse "
                "of the routine that could lead to producing "
                "invalid results."
            )
        else:
            self.__dict__[name] = item
