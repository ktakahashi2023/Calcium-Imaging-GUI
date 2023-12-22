import numpy as np
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QPushButton,
    QDialog,
    QGridLayout,
    QScrollArea,
    QSizePolicy
)
from ...icons import get_icon_from_resources


class AddStream(QDialog):
    def __init__(self):
        """
        Initializes an instance of the AddStream class. This constructor sets up the GUI elements
        such as labels, line edit fields, and buttons for adding a new stream.

        Attributes:
            arduino_pin_field (QLineEdit): A line edit widget for entering the Arduino pin information.
            log_text_field (QLineEdit): A line edit widget for entering log information.
        """

        super().__init__()

        self.arduino_pin_field = QSpinBox()
        self.arduino_pin_field.setPrefix("Pin:")

        self.log_text_field = QLineEdit()
        self.log_text_field.setPlaceholderText("Log:")

        confirm_button = QPushButton("Confirm")
        confirm_button.clicked.connect(self.on_confirm)

        back_button = QPushButton("Back")
        back_button.clicked.connect(self.reject)

        stream_layout = QGridLayout()
        stream_layout.addWidget(self.arduino_pin_field, 0, 0, 1, 2)
        stream_layout.addWidget(self.log_text_field, 1, 0, 1, 2)
        stream_layout.addWidget(back_button, 2, 0)
        stream_layout.addWidget(confirm_button, 2, 1)

        self.setLayout(stream_layout)

    def on_confirm(self):
        """
        Method called when the confirm button is clicked. It fetches user-entered data from the input fields
        and stores them in the instance attributes, converting numerical values to np.int32 type.

        Post-conditions:
            Sets the following attributes with user-provided values:
            - self.pin (np.int32): The pin  entered by the user.
            - self.log_text (str): The log text entered by the user.
        """

        self.pin = np.int32(self.arduino_pin_field.value())
        self.log_text = self.log_text_field.text()
        self.accept()


class AddedStreamWidget(QWidget):
    def __init__(self, unique_id: np.int32, pin, log_text):
        """
        Initializes an instance of the AddedStreamWidget class. This constructor sets up the widget to display
        information about an added stream.

        Parameters:
            pin (int): The pin of the stream.
            log_text (str): The log text associated with the stream.
            unique_id (np.int32): A unique identifier for the stream.

        Attributes:
            unique_id (np.int32): Stores the unique identifier for the stream.
            delete_button (QPushButton): A button for deleting the stream.
        """
        super().__init__()

        self.unique_id: np.int32 = unique_id

        self.delete_button = QPushButton()
        self.delete_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'minus_icon.png')
        )

        information_widget = QWidget()

        information_widget.setStyleSheet("""
        QWidget {
            border: 1px solid black;
            border-radius: 1px;
        }
        """
                                         )

        information_layout = QVBoxLayout()

        information_layout.addWidget(QLabel(f"Pin:{pin}"))
        information_layout.addWidget(QLabel(f"Log:{log_text}"))

        information_widget.setLayout(information_layout)

        layout = QGridLayout()
        layout.addWidget(self.delete_button, 0, 0)
        layout.addWidget(information_widget, 0, 1)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 90)

        self.setLayout(layout)

        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)


class ArduinoStreamsManager(QWidget):
    def __init__(self):
        """
        Initializes an instance of the ArduinoStreamsManager class. This constructor sets up the GUI elements
        for managing multiple streams, including buttons for adding and confirming streams, and a scroll area
        for displaying added streams.

        Attributes:
            streams_widgets (list of tuple[np.int32, dict[str, np.int32]]): A list to keep track of the added streams' widgets.
            _streams (list of tuple[np.int32, dict[str, Union[np.int32, str]]]): A private list to manage the streams' data.
        """
        super().__init__()

        self.add_stream_button = QPushButton("Add Stream")
        self.add_stream_button.setIcon(
            get_icon_from_resources('optogenetic_mask_curator.icons', 'plus_icon.jpg')
        )
        self.add_stream_button.clicked.connect(self.show_add_stream)

        self.scroll_streams = QScrollArea()
        self.scroll_streams.setWidgetResizable(True)

        self.scrollable_widget = QWidget()
        self.scrollable_layout = QVBoxLayout(self.scrollable_widget)

        self.scrollable_widget = QWidget()
        self.scrollable_layout = QVBoxLayout(self.scrollable_widget)
        self.scroll_streams.setWidget(self.scrollable_widget)

        self.confirm_button = QPushButton("Confirm")
        self.confirm_button.clicked.connect(self.close)

        layout = QVBoxLayout()
        layout.addWidget(self.add_stream_button)
        layout.addWidget(self.scroll_streams)
        layout.addWidget(self.confirm_button)
        self.setLayout(layout)

        self.streams_widgets: list[np.int32, dict[str, np.int32]] = []
        self._streams: list[np.int32, dict[str, np.int32|str]] = []

    @property
    def streams(self) -> list:
        """
        A property that returns stream data

        Returns:
            dict: A list of tuples.
        """

        streams = self._streams

        streams = list(map(lambda x: x[1], streams))

        return streams

    def show_add_stream(self):
        """
        Displays the AddStream dialog for adding a new stream. Updates the internal streams
        list based on the user input.
        """
        add_stream = AddStream()
        if add_stream.exec() == QDialog.DialogCode.Accepted:
            if len(self._streams) == 0:
                unique_id = 0
            else:
                unique_id = np.int32(max(map(lambda x: x[0], self._streams))) + 1
            self._streams.append(
                (
                    unique_id,
                    {'pin': add_stream.pin, 'log_text': add_stream.log_text}
                )
            )
            self.update_stream_list(
                unique_id,
                add_stream.pin,
                add_stream.log_text
            )

    def update_stream_list(self, unique_id, pin, log_text):
        """
        Updates the stream list widget with a new stream.

        Parameters:
            pin (int): The pin of the new stream.
            log_text (str): The log text of the new stream.
            unique_id (np.int32): The unique identifier of the new stream.
        """
        added = AddedStreamWidget(unique_id=unique_id, pin=pin, log_text=log_text)
        added.delete_button.clicked.connect(lambda: self.delete_stream(added))
        self.scrollable_layout.addWidget(added)
        self.scrollable_widget.setLayout(self.scrollable_layout)

    def delete_stream(self, stream_to_delete: AddedStreamWidget):
        """
        Deletes a stream from the list.

        Parameters:
            stream_to_delete (AddedStreamWidget): The stream widget to be deleted.
        """

        self.scrollable_layout.removeWidget(stream_to_delete)
        stream_to_delete.deleteLater()
        self._streams = [stream for stream in self._streams if stream[0] != stream_to_delete.unique_id]
