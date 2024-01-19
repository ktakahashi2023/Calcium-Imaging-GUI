import serial.tools.list_ports
from .pyfirmata import util


class ArduinoMixin:
    @staticmethod
    def get_available_ports():
        available_ports = []

        for port in serial.tools.list_ports.comports():
            if 'Arduino' in port.manufacturer or 'Arduino' in port.description:
                available_ports.append(port.device)

        return available_ports

    @staticmethod
    def get_available_pins(board):

        it = util.Iterator(board)
        it.start()

        digital_pins = []
        for digital_pin in board.digital:
            digital_pins.append(digital_pin.pin_number)

        analog_pins = []
        for analog_pin in board.analog:
            analog_pins.append(analog_pin.pin_number)

        available_pins: dict = {
            'digital': digital_pins,
            'analog': analog_pins
        }
        return available_pins
