# Python functions to perform pre-processing on input frames
import cv2
import numpy as np
import scipy


def downscale(frame, scale_factor: int):
    """
    Pre-processing function to downscale images by a given scale factor using Linear Interpolation
    :param frame: Input Frame data
    :param scale_factor (int): Downscale factor (Must be a positive, non-zero integer)
    :return resized_frame: Frame data downscaled by given scale_factor
    """

    return cv2.resize(frame, (int(frame.shape[1] / scale_factor), int(frame.shape[0] / scale_factor)), cv2.INTER_LINEAR)


def convolve_std(frame, kernel, image_ones):
    """
    This function is used to calculate local standard deviation of an image to suppress background and
    enhance noisy regions
    :param frame: Input frame data
    :param kernel: Kernel for calculating local standard deviation
    :param image_ones: A 2D matrix of size equal to image size and all elements in the matrix are valued 1
    :return: Local standard deviation image
    """
    s = scipy.signal.fftconvolve(frame, kernel, mode="same")
    ns = scipy.signal.fftconvolve(image_ones, kernel, mode="same")
    return np.sqrt(s ** 2 / ns)
