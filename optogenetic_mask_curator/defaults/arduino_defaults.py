from importlib import resources

import yaml


class ArduinoDefaults:
    def __init__(self, custom_file: str, factory_file: str):
        self.custom_file: str = custom_file
        self.factory_file: str = factory_file
        self.package = 'optogenetic_mask_curator.defaults'
        self.load_settings()
        self.factory_defaults: dict = self.load_yaml(self.package, self.factory_file)

    @property
    def defaults(self):
        return dict(
            ARDUINO_BOARD="COM4",
            LED_PORT=13,
            INPUT_PIN=0
        )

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


arduino_defaults = ArduinoDefaults(
    custom_file='pupillometry_custom.yaml.yaml',
    factory_file='pupillometry_factory.yaml'
)
