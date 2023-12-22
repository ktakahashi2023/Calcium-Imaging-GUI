class FlawedRetinotopicDataAcquisitionError(Exception):
    """
    Exception raised for errors in the alignment of wide-field and stimulus trials data.

    This exception is raised when there is a mismatch between the number of wide-field trials and the
    number of stimulus trials. Such a mismatch can indicate an issue with the data acquisition process,
    particularly the failure to save some of the wide-field trials.

    Attributes
    ----------
    message : str
        Explanation of the error indicating a potential flaw in the retinotopic data acquisition process.

    Methods
    -------
    __str__():
        Returns a string representation of the error message.

    Raises
    ------
    This exception is raised by data processing routines that require strict alignment between the
    number of wide-field trials and the number of stimulus trials. It indicates the necessity to reacquire
    data due to the critical nature of the alignment for accurate data analysis.

    """

    def __init__(self):
        pass

    def __str__(self):
        return (
            "A mismatch between the number of stimuli trials and the number of widefield trials was detected."
            " This is most likely due to the fact that the widefield failed to save some of the trials. It is"
            " indicated to reacquire data, since this routine will not allow the processing of flawed data."
        )
