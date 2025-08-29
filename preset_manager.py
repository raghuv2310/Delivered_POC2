import configparser
from PyQt5 import QtWidgets,QtCore,Qt
from PyQt5.QtGui import QIntValidator

DEFAULT_FPS = 1  # Default configurable FPS
DEFAULT_MAX_DURATION = 120  # Default maximum duration
FPS_RANGE = (1, 60)  # FPS range
DURATION_RANGE = (1, 120)  # Duration range

class PresetManager(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pre-set Manager")
        self.setGeometry(100, 100, 400, 400)

        self.config_path = "config.ini"
        self.config = configparser.ConfigParser()
        self.config.read(self.config_path)

        # UI Layout
        layout = QtWidgets.QVBoxLayout()

        # Non-editable Threshold Label
        self.threshold_label = QtWidgets.QLabel("Threshold values for Noise Detection module")
        layout.addWidget(self.threshold_label)
        
        # Read threshold values and display them
        if self.config.has_section("THRESHOLDS"):
            for key, value in self.config.items("THRESHOLDS"):
                label = QtWidgets.QLabel(f"{key} = {value}")
                label.setStyleSheet("background-color: lightgray; padding: 3px; border-radius: 5px;")
                layout.addWidget(label)

        # Label for Save FPS
        self.fps_label = QtWidgets.QLabel("Incoming video FPS:")
        self.fps_value_label = QtWidgets.QLabel("60")  # Fixed FPS value as a label
        self.fps_value_label.setStyleSheet("background-color: lightgray; padding: 3px; border-radius: 5px;")
        layout.addWidget(self.fps_label)
        layout.addWidget(self.fps_value_label)

        # Input field for Configurable FPS
        self.config_fps_label = QtWidgets.QLabel("Number of frames to be processed per second:")
        self.config_fps_input = QtWidgets.QLineEdit()
        self.config_fps_input.setPlaceholderText(f"Enter frames ({FPS_RANGE[0]}-{FPS_RANGE[1]})")
        self.config_fps_input.setValidator(QIntValidator(*FPS_RANGE, self))
        layout.addWidget(self.config_fps_label)
        layout.addWidget(self.config_fps_input)
        
        # Input field for Maximum duration
        self.max_duration_label = QtWidgets.QLabel("Maximum Recording Duration (seconds):")
        self.max_duration_input = QtWidgets.QLineEdit()
        self.max_duration_input.setPlaceholderText(f"Enter duration ({DURATION_RANGE[0]}-{DURATION_RANGE[1]} seconds)")
        self.max_duration_input.setValidator(QIntValidator(*DURATION_RANGE, self))
        layout.addWidget(self.max_duration_label)
        layout.addWidget(self.max_duration_input)
        
        if self.config.has_section("VIDEO"):
            configurable_fps = self.config["VIDEO"].get("configurable_fps",str(DEFAULT_FPS))
            max_duration = self.config["VIDEO"].get("max_duration", str(DEFAULT_MAX_DURATION))
        else:
            configurable_fps = str(DEFAULT_FPS)
            max_duration = str(DEFAULT_MAX_DURATION)

        self.config_fps_input.setText(configurable_fps)
        self.max_duration_input.setText(max_duration)

        # Save Button
        self.save_button = QtWidgets.QPushButton("Save")
        self.save_button.setFixedSize(100, 40)
        self.save_button.clicked.connect(self.save_preset_manager_config)
        layout.addWidget(self.save_button,alignment=QtCore.Qt.AlignCenter)

        self.setLayout(layout)

    def save_preset_manager_config(self):
        """Save the selected FPS, configurable FPS, and max duration to config.ini."""
        selected_fps = self.fps_value_label.text() 
        configurable_fps = self.config_fps_input.text().strip() or str(DEFAULT_FPS)
        max_duration = self.max_duration_input.text().strip() or str(DEFAULT_MAX_DURATION)

        # Validate Configurable FPS
        if not configurable_fps.isdigit():
            QtWidgets.QMessageBox.warning(self, "Error", "Please enter a valid Configurable FPS value (integer).")
            return

        configurable_fps = int(configurable_fps)
        
        # Validate Max Duration
        if not max_duration.isdigit():
            QtWidgets.QMessageBox.warning(self, "Error", "Please enter a valid Max Duration value (integer).")
            return

        max_duration = int(max_duration)

        # Ensure Configurable FPS is within the valid range (1 to 10)
        if not (FPS_RANGE[0] <= configurable_fps <= FPS_RANGE[1]):
            QtWidgets.QMessageBox.warning(self, "Error", f"Configurable FPS must be between {FPS_RANGE[0]} and {FPS_RANGE[1]}.")
            return

        if not (DURATION_RANGE[0] <= max_duration <= DURATION_RANGE[1]):
            QtWidgets.QMessageBox.warning(self, "Error", f"Max Duration must be between {DURATION_RANGE[0]} and {DURATION_RANGE[1]} seconds.")
            return

        # Ensure VIDEO section exists
        if not self.config.has_section("VIDEO"):
            self.config.add_section("VIDEO")

        # Set configuration values
        self.config.set("VIDEO", "save_fps", selected_fps)
        self.config.set("VIDEO", "configurable_fps", str(configurable_fps))
        self.config.set("VIDEO", "max_duration", str(max_duration))

        # Write to config file
        with open(self.config_path, "w") as config_file:
            self.config.write(config_file)

        QtWidgets.QMessageBox.information(
            self, 
            "Success",
            f"Configuration saved\n")
        self.close()
