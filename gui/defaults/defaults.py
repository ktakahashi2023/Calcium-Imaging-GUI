from importlib import resources

import yaml


class Defaults:
    def __init__(self, custom_file: str, factory_file: str):
        self.custom_file: str = custom_file
        self.factory_file: str = factory_file
        self.package = 'gui.defaults'
        self.load_settings()
        self.factory_defaults: dict = self.load_yaml(self.package, self.factory_file)

    @property
    def defaults(self):
        defaults = {}
        for default_name in self.defaults_list:
            defaults[default_name] = getattr(self, default_name)['default']
        return defaults

    def load_settings(self):

        if resources.is_resource(self.package, self.custom_file):
            settings = self.load_yaml(self.package, self.custom_file)
        else:
            settings = self.load_yaml(self.package, self.factory_file)

        self.defaults_list: list = []
        for key, value in settings.items():
            self.defaults_list.append(key)
            setattr(self, key, value)

    @staticmethod
    def load_yaml(package, file_name):
        with resources.open_text(package, file_name) as file:
            return yaml.safe_load(file)
