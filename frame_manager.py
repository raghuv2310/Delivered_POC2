import gc
import os
import configparser
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
import logging
import time
import re


class FrameManager(QThread):
    """
    Advanced Frame Manager for intelligent frame selection and fetching with detailed timing in ms
    """

    frame_queue_updated = pyqtSignal(object)
    processing_error = pyqtSignal(str)
    frame_ready = pyqtSignal(np.ndarray)

    def __init__(self, frame_queue, config_path="config.ini", frames_dir=None):
        super().__init__()
        self.config_path = config_path
        self.frames_dir = frames_dir
        self.frame_queue = frame_queue
        self.selected_fps = 1  # Default value
        self.max_duration = 120  # Default duration (seconds)
        self.is_running = False
        self.logger = self.setup_logger()

    def setup_logger(self):
        """Setup comprehensive logging"""
        logger = logging.getLogger(__name__)
        logger.disabled = True
        logger.setLevel(logging.DEBUG)

        return logger

    def read_config(self):
        """Read FPS and max_duration configuration"""
        try:
            config = configparser.ConfigParser()
            config.read(self.config_path)

            self.live_fps = config.getint("VIDEO", "live_fps")
            self.selected_fps = config.getint("VIDEO", "configurable_fps", fallback=2)

            if not (1 <= self.selected_fps <= 60):
                raise ValueError(
                    f"Invalid FPS: {self.selected_fps}. Must be between 1 and 60."
                )

            self.max_duration = config.getint("VIDEO", "max_duration", fallback=120)

            if not (1 <= self.max_duration <= 120):
                raise ValueError(
                    f"Invalid max_duration: {self.max_duration}. Must be between 1 and 120 seconds."
                )
           
            self.logger.info(
                f"Configured FPS: {self.selected_fps}, Max Duration: {self.max_duration} seconds"
            )
        except Exception as e:
            self.logger.error(f"Config reading error: {e}")
            self.selected_fps = 1
            self.max_duration = 120

    def fetch_frames(self):
        """
        Fetch 10-bit RGB raw frames, process them, and add to queue with timing details in ms
        """
        try:
            base_dir = os.getcwd()
            input_data_folder = os.path.join(base_dir, "input_data")
            display_data_folder = os.path.join(base_dir, "display_data")

            if not os.path.exists(input_data_folder):
                error_msg = f"Input data directory not found: {input_data_folder}"
                self.logger.error(error_msg)
                self.processing_error.emit(error_msg)
                return []

            os.makedirs(display_data_folder, exist_ok=True)
            processing_fps = self.selected_fps
            selected_frames = []
            processed_frame_count = 0
            total_expected_frames = self.selected_fps * self.max_duration
            
            self.logger.info(f"Fetching frames from: {input_data_folder}")
            self.logger.info(f"Saving converted frames to: {display_data_folder}")
            self.logger.info(f"Processing FPS: {processing_fps}")
            time.sleep(1)  # Increased buffer for capturing initial 60 frames

            while self.is_running:
                all_frames = [f for f in os.listdir(input_data_folder) if f.endswith(".raw")]
                if not all_frames:
                    self.logger.warning("No raw frames found in input_data. Waiting for frames...")
                    time.sleep(0.5)
                    continue

                all_frames.sort(key=lambda x: int(re.search(r"\d+", x).group()))
                total_available_frames = len(all_frames)

                retry_attempts = 3
                retries = 0
                while (processed_frame_count + 60 <= total_available_frames or retries < retry_attempts):
                    total_available_frames = len(all_frames)

                    if processed_frame_count + 60 <= total_available_frames:
                        chunk = all_frames[processed_frame_count : processed_frame_count + 60]
                        step = round(self.live_fps / processing_fps)
                        selected_indices = [i * step for i in range(processing_fps)]
                        selected_indices = [idx for idx in selected_indices if idx < len(chunk)]
                        selected_chunk_frames = [chunk[idx] for idx in selected_indices]

                        for frame_file in selected_chunk_frames:
                            if len(selected_frames) >= total_expected_frames:
                                break

                            frame_path = os.path.join(input_data_folder, frame_file)
                            start_time_open = time.time()
                            frame_data = self.open_raw_file(frame_path)
                            end_time_open = time.time()
                            self.logger.info(f"OpenRawFile - {frame_file}: {(end_time_open - start_time_open) * 1000:.2f} ms")

                            if frame_data is not None:
                                start_time_convert = time.time()
                                converted_frame, converted_path = self.convert_10bit_to_8bit(frame_data, frame_file, display_data_folder)
                                end_time_convert = time.time()
                                self.logger.info(f"Convert10to8 - {frame_file}: {(end_time_convert - start_time_convert) * 1000:.2f} ms")

                                if converted_frame is not None:
                                    start_time_push = time.time()
                                    self.push_to_queue(converted_frame, converted_path)
                                    end_time_push = time.time()
                                    self.logger.info(f"PushToQueue - {frame_file}: {(end_time_push - start_time_push) * 1000:.2f} ms")
                                    selected_frames.append(converted_path)

                        processed_frame_count += 60
                        retries = 0
                    else:
                        if retries < retry_attempts:
                            self.logger.info("Not enough frames for a full chunk. Waiting...")
                            time.sleep(0.5)
                            all_frames = [f for f in os.listdir(input_data_folder) if f.endswith(".raw")]
                            all_frames.sort(key=lambda x: int(re.search(r"\d+", x).group()))
                            retries += 1
                        else:
                            self.logger.info("Retry limit reached, moving to final chunk.")
                            break

                # Final chunk logic
                remaining_frames = all_frames[processed_frame_count:]
                remaining_count = len(remaining_frames)

                if remaining_count > 0 and len(selected_frames) < total_expected_frames:
                    self.logger.info(f"Processing final chunk of {remaining_count} frames.")
                    frames_to_select = min(processing_fps, total_expected_frames - len(selected_frames), remaining_count)

                    # Use linspace to get evenly spaced indices
                    selected_indices = list(np.linspace(0, remaining_count - 1, frames_to_select, dtype=int))
                    selected_chunk_frames = [remaining_frames[i] for i in selected_indices]

                    for frame_file in selected_chunk_frames:
                        if len(selected_frames) >= total_expected_frames:
                            break

                        frame_path = os.path.join(input_data_folder, frame_file)
                        start_time_open = time.time()
                        frame_data = self.open_raw_file(frame_path)
                        end_time_open = time.time()
                        self.logger.info(f"OpenRawFile - {frame_file}: {(end_time_open - start_time_open) * 1000:.2f} ms")

                        if frame_data is not None:
                            start_time_convert = time.time()
                            converted_frame, converted_path = self.convert_10bit_to_8bit(frame_data, frame_file, display_data_folder)
                            end_time_convert = time.time()
                            self.logger.info(f"Convert10to8 - {frame_file}: {(end_time_convert - start_time_convert) * 1000:.2f} ms")

                            if converted_frame is not None:
                                start_time_push = time.time()
                                self.push_to_queue(converted_frame, converted_path)
                                end_time_push = time.time()
                                self.logger.info(f"PushToQueue - {frame_file}: {(end_time_push - start_time_push) * 1000:.2f} ms")
                                selected_frames.append(converted_path)

                # Exit condition
                if len(selected_frames) >= total_expected_frames:
                  
                    break

            # Final trim for safety
            if len(selected_frames) > total_expected_frames:
                selected_frames = selected_frames[:total_expected_frames]
               
            elif len(selected_frames) < total_expected_frames:
                self.logger.warning(f"Only {len(selected_frames)} frames collected, expected {total_expected_frames}")

            self.logger.info(f"Stored frames: {selected_frames[:10]} ... {selected_frames[-10:]}")
            return selected_frames

        except Exception as e:
            error_msg = f"Error accessing captured frames: {e}"
            self.logger.error(error_msg)
            self.processing_error.emit(error_msg)
            return []


    def open_raw_file(self, frame_path):
        """Open and read raw frame file"""
        try:
            raw_data = np.fromfile(frame_path, dtype=np.uint32).newbyteorder(">")
            expected_size = 1920 * 1080
            if raw_data.size != expected_size:
                self.logger.error(
                    f"Frame size mismatch! Expected {expected_size}, but got {raw_data.size}"
                )
                return None
            return raw_data
        except Exception as e:
            self.logger.error(f"Error opening raw file {frame_path}: {e}")
            return None

    def convert_10bit_to_8bit(self, raw_data, frame_file, display_folder):
        """Convert 10-bit packed RGB frame to 8-bit RGB and save with timing"""
        try:
            # Conversion step
            raw_data = raw_data.reshape((1080, 1920))
            r_channel = (raw_data >> 20) & 0x3FF
            g_channel = (raw_data >> 10) & 0x3FF
            b_channel = raw_data & 0x3FF

            del raw_data
            gc.collect()

            rgb_data = np.stack(
                [
                    (r_channel / 4).astype(np.uint8),
                    (g_channel / 4).astype(np.uint8),
                    (b_channel / 4).astype(np.uint8),
                ],
                axis=-1,
            )

            del r_channel, g_channel, b_channel
            gc.collect()

            # Writing step with timing
            output_filename = os.path.join(display_folder, os.path.basename(frame_file))
            start_time_write = time.time()
            rgb_data.tofile(output_filename)
            end_time_write = time.time()
            write_duration_ms = (end_time_write - start_time_write) * 1000
            self.logger.info(
                f"Write8BitImage - {os.path.basename(frame_file)}: {write_duration_ms:.2f} ms"
            )
            self.logger.info(f"Converted frame saved: {output_filename}")

            return rgb_data, output_filename

        except Exception as e:
            self.logger.error(f"Error converting 10-bit frame {frame_file}: {e}")
            return None, None

    def push_to_queue(self, converted_frame, converted_path):
        """Push converted frame to queue"""
        try:
            while self.frame_queue.full():
                self.logger.warning(
                    "Queue is full. Waiting before adding new frames..."
                )
                time.sleep(1.5)

            converted_frame = converted_frame.astype(np.uint8)
            self.frame_queue.put((converted_frame, converted_path))
            self.logger.info(
                f"Converted frame added to queue: {os.path.basename(converted_path)}, Queue size: {self.frame_queue.qsize()}"
            )
        except Exception as e:
            self.logger.error(f"Error pushing to queue {converted_path}: {e}")

    def run(self):
        """Comprehensive frame processing workflow"""
        self.is_running = True
        self.logger.info("FrameManager thread started!")

        try:
            self.msleep(1000)
            self.read_config()
            frames_selected = self.fetch_frames()
            if not frames_selected:
                self.logger.warning("No frames were selected.")
            self.frame_queue_updated.emit(self.frame_queue)
            self.logger.info("Frame Manager processing completed successfully.")

        except Exception as e:
            error_msg = f"Frame Manager critical error: {e}"
            self.logger.critical(error_msg)
            self.processing_error.emit(error_msg)

        finally:
            self.is_running = False
            self.logger.info("Frame Manager thread terminated")

    def stop(self):
        """Graceful thread termination"""
        self.is_running = False
        self.wait()
        self.logger.info("Frame Manager stopped")
