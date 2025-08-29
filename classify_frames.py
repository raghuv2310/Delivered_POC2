import gc
import logging
import os
import re
import time
import numpy as np
from noise_quant.detectframe import *
import imageio.v3 as io
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import queue
import GPUtil

class FrameClassifier(QThread):
    frame_classification_done = pyqtSignal(int, str, float, str)
    video_classification_done = pyqtSignal(float)
    classification_time_done = pyqtSignal(float)

    def __init__(self, frame_queue, config, parent=None):
        super(FrameClassifier, self).__init__(parent)
        self.frame_queue = frame_queue
        self.total_time = 0
        self.producer_done = False

        # Load thresholds from config
        self.scale_factor = int(config["DEFAULT"]["scale"])
        self.thresh_blackout = float(config["THRESHOLDS"]["F.blackout"])
        self.thresh_syncout = float(config["THRESHOLDS"]["F.syncout"])
        self.thresh_Elow = float(config["THRESHOLDS"]["E.low"])
        self.thresh_Ehigh = float(config["THRESHOLDS"]["E.high"])
        self.thresh_A = float(config["THRESHOLDS"]["A.high"])
        self.thresh_B = float(config["THRESHOLDS"]["B.high"])
        self.thresh_C = float(config["THRESHOLDS"]["C.high"])
        self.thresh_D = float(config["THRESHOLDS"]["D.low"])
        self.ref_frame = None

        self.conv_kernel = np.ones((13, 8))
        self.dilation_kernel = np.ones((9, 9))
        self.gaussian_sigmaX = 1.2
        self.classifications = []

        # Set up logger
        self.logger = self.setup_logger()

    def setup_logger(self):
        """Set up logging for FrameClassifier."""
        logger = logging.getLogger("FrameClassifier")
        logger.disabled = True
        logger.setLevel(logging.DEBUG)
        return logger


    def classify_frame(self, frame, frame_num):
        """
        Classifies frames based on noise and image quality.
        """
      
        try:
            current_frame = frame
            current_frame = downscale(frame, self.scale_factor)
            self.image_ones = np.ones((frame.shape[0], frame.shape[1]))

            if self.ref_frame is None:
                self.ref_frame = current_frame

            blackout, val = detect_blackout(current_frame, self.thresh_blackout)
            if blackout:
                return ["F", val]

            discolored, val = detect_discoloration(current_frame, self.thresh_Elow, self.thresh_Ehigh)
            if discolored:
                return ["E", val]

            syncout, val = detect_syncout(self.ref_frame, current_frame, self.thresh_syncout)
            if syncout:
                return ["F", val]

            self.ref_frame = current_frame

            noise_val = quantify_noise(frame, self.gaussian_sigmaX, self.conv_kernel,
                                       self.dilation_kernel, self.image_ones)
            stripe_val = quantify_stripe_noise(frame, self.dilation_kernel)
            stripe_present = stripe_val > self.thresh_D

            current_val = noise_level_classify(noise_val, self.thresh_A, self.thresh_B, self.thresh_C)

            if (current_val in ["A", "B", "C"]) and not stripe_present:
                return [current_val, noise_val]
            elif (current_val == "A") and stripe_present:
                return ["C", stripe_val]
            elif (current_val in ["B", "C"]) and stripe_present:
                return ["D", stripe_val]
            else:
                return ["X", 0]

        except Exception as e:
            self.logger.error(f" Error classifying frame {frame_num}: {e}")
            return ["X", 0]
        

    def adaptive_sleep(self,base_sleep=0.01, max_sleep=0.2, gpu_threshold=80, check_interval=1):
        """Dynamically adjusts sleep time based on GPU usage, limiting frequent checks."""
        static_counter = getattr(self, "counter", 0)  # Persistent counter
        static_counter += 1

        if static_counter % check_interval == 0:  # Only check GPU usage every N iterations
            try:
                gpu_load = GPUtil.getGPUs()[0].load * 100  # Get GPU usage in percentage
                self.gpu_load = gpu_load  # Store last checked value
            except Exception as e:
                self.gpu_load = None  # If check fails, prevent crashes
                print(f"Warning: GPU monitoring failed: {e}")

        if self.gpu_load and self.gpu_load > gpu_threshold:
            sleep_time = min(max_sleep, base_sleep * (self.gpu_load / gpu_threshold))
            time.sleep(sleep_time)  # Apply adaptive sleep
        else:
            time.sleep(base_sleep)  # Default sleep

        self.counter = static_counter  # Store counter for next call

   
    def run(self):
        """Runs the FrameClassifier loop to process 8-bit RGB frames from the queue."""
   
        self.is_running = True
        self.total_time = 0
   
        expected_width = 1920
        expected_height = 1080
        expected_channels = 3  # 3 channels for RGB
   
        self.logger.info("FrameClassifier started (Processing 8-bit RGB frames)")
   
        wait_count = 0  # Counter for empty queue wait time
   
        while self.is_running:
            try:
                if self.frame_queue.empty():
                    wait_count += 1  #  Increment wait count
                    if wait_count >= 10:  #  Stop if queue is empty for too long
                        self.logger.info("Queue is empty. Stopping classification...")
                        break
                    self.logger.warning("Queue is empty. Waiting for frames...")
                    time.sleep(0.8)
                    continue
   
                #  Reset wait counter when frames arrive
                wait_count = 0
   
                queue_start_time = time.time()
                frame_data = self.frame_queue.get(timeout=2)
                queue_retrieve_time = round((time.time() - queue_start_time) * 1000, 2)
   
                if isinstance(frame_data, tuple) and len(frame_data) == 2:
                    frame_rgb, frame_path = frame_data
                    frame_name = os.path.basename(frame_path)
                    self.logger.info(f"Memory allocated for frame_rgb")
                else:
                    self.logger.error(
                        f"Invalid queue item: {type(frame_data)}. Expected (ndarray, str)."
                    )
                    continue
   
                #  Extract frame number
                match = re.search(r"\d+", frame_name)
                frame_num = int(match.group()) if match else -1
   
                self.logger.info(f"Processing frame {frame_num} from: {frame_path}")
   
                #  Validate Image
                if not isinstance(frame_rgb, np.ndarray) or frame_rgb.shape != (
                    expected_height,
                    expected_width,
                    expected_channels,
                ):
                    self.logger.error(
                        f"Invalid frame {frame_num} - Incorrect shape {frame_rgb.shape}"
                    )
                    continue
                frame_start_time = time.time()    
                #  Classify Frame
                try:
                    noise_class, noise_value = self.classify_frame(frame_rgb, frame_num)
                except Exception as e:
                    self.logger.error(f"Error classifying frame {frame_num}: {e}")
                    continue    
                #  Calculate Processing Time
                frame_time = round((time.time() - frame_start_time) * 1000, 2)
               
                # Add queue retrieval time to total processing time
                total_frame_time = frame_time + queue_retrieve_time
                self.total_time += total_frame_time
   
                #  Emit Classification Result
                self.frame_classification_done.emit(
                    frame_num, noise_class, noise_value, frame_path
                )
   
                self.logger.info(
                    f"Frame {frame_num} classified as {noise_class}, Noise Value: {noise_value}, "
                    f"Classification Time: {frame_time} ms, Queue Retrieve Time: {queue_retrieve_time} ms, "
                    f"Total Frame Time: {total_frame_time} ms"
                )
   
                del frame_rgb
                self.frame_queue.task_done()
                gc.collect()
   
                self.logger.info(
                    f"Frame {frame_num} removed from queue. Queue size: {self.frame_queue.qsize()}"
                )
                self.adaptive_sleep()  # Dynamically adjust sleep time
   
            except queue.Empty:
                self.logger.debug("Frame queue empty, waiting for more frames...")
                time.sleep(1)
                continue
            except Exception as e:
                self.logger.error(f"Unexpected error processing frame: {e}")
   
        #  Ensure Final Classification Time is Emitted
        self.logger.info(f"Final classification time: {self.total_time} ms")
        self.classification_time_done.emit(self.total_time)
   
        # Stop Classifier
        self.is_running = False
        self.logger.info("FrameClassifier stopped.")

    def stop(self):
        """Stops the frame classifier."""
        self.is_running = False
        self.logger.info(" FrameClassifier stopped.")
