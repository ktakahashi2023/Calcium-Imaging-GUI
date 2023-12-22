from importlib import resources

import yaml


class GaborDefaults:
    def __init__(self, custom_file: str, factory_file: str):
        self.custom_file: str = custom_file
        self.factory_file: str = factory_file
        self.package = 'optogenetic_mask_curator.defaults'
        self.load_settings()
        self.factory_defaults: dict = self.load_yaml(self.package, self.factory_file)

    @property
    def defaults(self):
        return {
            "CAMERA_SAMPLING_RATE": self.CAMERA_SAMPLING_RATE,
            "ANALOG_SAMPLING_RATE": self.ANALOG_SAMPLING_RATE,
            "STIMULUS_LINE": self.STIMULUS_LINE,
            "BLUE_LINE": self.BLUE_LINE,
            "VIOLET_LINE": self.VIOLET_LINE,
            "KERNEL_SMOOTHING_FACTOR": self.KERNEL_SMOOTHING_FACTOR
        }

    def load_settings(self):

        if resources.is_resource(self.package, self.custom_file):
            settings = self.load_yaml(self.package, self.custom_file)
        else:
            settings = self.load_yaml(self.package, self.factory_file)

        for key, value in settings.items():
            setattr(self, key, value)

    def load_yaml(self, package, file_name):
        with resources.open_text(package, file_name) as file:
            return yaml.safe_load(file)


gabor_defaults = GaborDefaults(
    custom_file='experiment_parameters_custom.yaml',
    factory_file='gabor_mapping_factory.yaml'
)
