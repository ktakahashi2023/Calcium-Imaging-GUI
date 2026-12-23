from importlib import resources

import yaml


class Defaults:
    _defaults_list: list
    _defaults_dropdown_list: list

    def __init__(self, custom_file: str, factory_file: str):
        self.custom_file: str = custom_file
        self.factory_file: str = factory_file
        self.package = 'gui.defaults'
        self._defaults_list = []
        self._defaults_dropdown_list = []
        self.load_settings()
        self.factory_defaults: dict = self.load_yaml(self.package, self.factory_file)

    @property
    def defaults(self):
        defaults = {}
        for default_name in self._defaults_list:
            defaults[default_name] = getattr(self, default_name)['default']
        return defaults

    def load_settings(self):

        if resources.is_resource(self.package, self.custom_file):
            settings = self.load_yaml(self.package, self.custom_file)
        else:
            settings = self.load_yaml(self.package, self.factory_file)

        for key, value in settings.items():
            if value['dropdown']:
                self._defaults_dropdown_list.append(key)
            else:
                self._defaults_list.append(key)
            setattr(self, key, value)

    @staticmethod
    def load_yaml(package, file_name):
        with resources.open_text(package, file_name) as file:
            return yaml.safe_load(file)
