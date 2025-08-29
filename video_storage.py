import os
import re
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
import time  # Import time for waiting mechanism
import configparser

class VideoDisplayThread(QThread):
    frame_ready = pyqtSignal(QPixmap)  # Signal to send frame for UI update

    def __init__(self, display_folder, config_path="config.ini", parent=None):
        super(VideoDisplayThread, self).__init__(parent)
        self.display_folder = display_folder
        self.is_running = True

        # Read max_duration and FPS from config.ini
        self.config = configparser.ConfigParser()
        self.config.read(config_path)
        self.max_duration = int(self.config.get("VIDEO", "max_duration", fallback="120"))  # Default = 120s
        self.target_fps = int(self.config.get("VIDEO", "configurable_fps"))  # Configurable FPS
        self.frame_interval = int(1000 / self.target_fps)  # Sleep time per frame in milliseconds
        self.processed_frames = set()  # Track displayed frames

    def run(self):
        """ Continuously fetch and display frames at configured FPS """
        self.start_time = time.time()  # Store start time

        while self.is_running:
            # Wait for folder creation before proceeding
            if not os.path.exists(self.display_folder):
                print(f"Waiting for {self.display_folder} to be created...")
                time.sleep(2)
                continue
            
            # Stop when max_duration is reached
            if time.time() - self.start_time >= self.max_duration:
                print(f"Max duration {self.max_duration} seconds reached. Stopping display thread.")
                self.stop()
                return

            frame_files = sorted(
                [f for f in os.listdir(self.display_folder) if f.endswith('.raw') and f not in self.processed_frames],
                key=lambda x: int(re.search(r'\d+', x).group())
            )

            # Display only new frames per second as per configured FPS
            frames_to_display = frame_files[:self.target_fps]

            for frame_file in frames_to_display:
                if not self.is_running:
                    
                    return  # Exit safely if stopped

                frame_path = os.path.join(self.display_folder, frame_file)
                self.processed_frames.add(frame_file)  # Mark frame as processed

                # Read frame efficiently
                frame_data = np.fromfile(frame_path, dtype=np.uint8)
                if frame_data.size == 0:
                    continue  # Skip if empty

                expected_size = 1080 * 1920 * 3
                actual_size = frame_data.size

                if actual_size != expected_size:
                    print(f"Warning: Frame data size mismatch. Expected {expected_size}, but got {actual_size}. Skipping frame {frame_file}.")
                    continue
                
                frame_rgb = frame_data.reshape((1080, 1920, 3))  # Adjust resolution

                # Convert NumPy array to QPixmap
                height, width, _ = frame_rgb.shape
                qimg = QImage(frame_rgb.data, width, height, width * 3, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimg)

                self.frame_ready.emit(pixmap)  # Send frame to UI

                # Free memory immediately
                del frame_rgb, frame_data, qimg, pixmap

            self.msleep(self.frame_interval)  # Ensure smooth playback

    def stop(self):
        """ Stop the thread safely """
        print("Stopping VideoDisplayThread...")
        self.is_running = False
        self.quit()
        self.wait()

