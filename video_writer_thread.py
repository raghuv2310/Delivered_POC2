import os
import cv2
import time
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from datetime import datetime
 
class VideoWriterThread(QThread):
    video_processing_started = pyqtSignal()
    video_processing_finished = pyqtSignal(str)
 
    def __init__(self, input_folder, output_video, width, height, framerate, max_duration):
        super().__init__()
        self.input_folder = input_folder
        self.output_directory = os.path.join(os.getcwd(), "recording")
        os.makedirs(self.output_directory, exist_ok=True)
 
        # Delete old videos before creating a new one
        self._delete_old_videos()
 
        # Generate unique filename with timestamp
        base, ext = os.path.splitext(output_video)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_filename = f"{base}_{timestamp}{ext}"
 
        self.output_video = os.path.join(self.output_directory, unique_filename)
        self.width = width
        self.height = height
        self.framerate = framerate
        self.max_duration = max_duration
        self.total_frames_needed = int(max_duration * framerate)

 
    def _delete_old_videos(self):
        """Delete existing video files in the output directory."""
        video_extensions = (".mp4", ".avi", ".mov", ".mkv")
        for filename in os.listdir(self.output_directory):
            if filename.lower().endswith(video_extensions):
                try:
                    file_path = os.path.join(self.output_directory, filename)
                    os.remove(file_path)
                    print(f"Deleted old video: {filename}")
                except Exception as e:
                    print(f"Failed to delete {filename}: {e}")
 
    def run(self):
        time.sleep(5)
        self.video_processing_started.emit()
        print("Starting video generation...")
 
        raw_files = sorted([f for f in os.listdir(self.input_folder) if f.endswith(".raw")])
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        video_writer = cv2.VideoWriter(self.output_video, fourcc, self.framerate, (self.width, self.height))
 
        start_time = time.time()
 
        for raw_file in raw_files:
            elapsed_time = time.time() - start_time
            if elapsed_time >= self.max_duration:
                print(f"Stopping video processing after {self.max_duration} seconds")
                break
 
            raw_path = os.path.join(self.input_folder, raw_file)
 
            with open(raw_path, "rb") as f:
                raw_data = np.frombuffer(f.read(), dtype=np.uint8)
 
            if raw_data.size != self.width * self.height * 3:
                print(f"Skipping {raw_file}: Unexpected size {raw_data.size}")
                continue
 
            frame = raw_data.reshape((self.height, self.width, 3))
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            video_writer.write(frame)
 
        video_writer.release()
        print(f"Video saved as {self.output_video}")
        self.video_processing_finished.emit(self.output_video)


    