import sys
import json

from pyfirmata import Arduino, util

port = sys.argv[1]
board = Arduino(port)

it = util.Iterator(board)
it.start()
board.analog[0].enable_reporting()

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

print(json.dumps(available_pins))
