import subprocess

import serial.tools.list_ports
from pyfirmata import Arduino, util

from importlib import resources
from gui.constants import arduino_constants


class ArduinoMixin:
    @staticmethod
    def get_available_boards():
        available_boards = []

        for port in serial.tools.list_ports.comports():
            if 'Arduino' in port.manufacturer or 'Arduino' in port.description:
                available_boards.append(port)

        return available_boards

    @staticmethod
    def get_available_pins(port):
        script_path = resources.files('gui.main_window.arduino.utils') / 'get_available_pins.py'

        result = subprocess.run(
            [arduino_constants.PYTHON37, str(script_path), str(port)],
            stdout=subprocess.PIPE,
            text=True
        )

        output = result.stdout.strip()

        available_pins = eval(output)

        return available_pins
