# Python functions for detecting noise types from input frames (Black-out / Out-of-sync / Discoloration)
import cv2
from .preprocess import *


def detect_blackout(current_frame, threshold):
    """
    Function to detect if an input frame is blacked-out
    :param current_frame: Input Frame data
    :param threshold: Threshold
    :returns Boolean - True if input frame is Blacked-out, False if not
    """
    gray_img = cv2.cvtColor(current_frame, cv2.COLOR_RGB2GRAY)
    gray_img[gray_img > 35] = 255
    val = np.mean(gray_img)
    return val < threshold, val


def detect_syncout(reference_frame, current_frame, threshold):
    """
    Function to identify if a current frame is out-of-sync by comparing it with a reference frame
    :param reference_frame: The reference frame i.e., in-sync frame
    :param current_frame: The frame under test
    :param threshold: Threshold
    :return: Boolean - True if current frame is out-of-sync, False if not
    """
    gray_ref = cv2.cvtColor(reference_frame, cv2.COLOR_RGB2GRAY)
    gray_img = cv2.cvtColor(current_frame, cv2.COLOR_RGB2GRAY)

    gray_ref[gray_ref>5] = 255
    gray_img[gray_img>5] = 255
    diff = cv2.absdiff(gray_img, gray_ref)
    val = np.mean(diff)

    return val > threshold, val

def detect_discoloration(current_frame, threshold_low, threshold_high):
    """
    Discolored frames shall have a uniform colors and reduced contrast between colors.
    This function identifies whether an input frame is discolored or not
    :param current_frame: The frame under test
    :param threshold_low: Lower-bound of acceptable range
    :param threshold_high: Upper-bound of acceptable range
    :returns True is frame is discolored
    """
    color_means = np.mean(current_frame, axis=(0, 1))
    std_color_means = np.std(color_means)

    lum_img = cv2.cvtColor(current_frame, cv2.COLOR_RGB2LAB)[:,:,0]
    l_mean = np.mean(lum_img)
    color_val = l_mean/std_color_means

    return not(threshold_low <= color_val <= threshold_high), color_val


def quantify_noise(current_frame, sigmaX, kernel, dilate_kernel, image_ones):
    """
    :param current_frame:
    :param sigmaX:
    :param kernel:
    :param dilate_kernel:
    :param image_ones:
    :return:
    """
    thresh_reference = 20
    thresh_normal = 100
    frame = cv2.cvtColor(current_frame, cv2.COLOR_RGB2GRAY)

    laplace = cv2.Laplacian(frame, cv2.CV_8U)
    std_img = np.uint8(convolve_std(laplace, kernel, image_ones) > thresh_normal)

    noise_ref = cv2.GaussianBlur(frame, (5, 5), sigmaX)
    laplace_ref = cv2.Laplacian(noise_ref, cv2.CV_8U)
    std_ref = np.uint8(convolve_std(laplace_ref, kernel, image_ones) > thresh_reference)
    std_ref = cv2.dilate(std_ref, dilate_kernel)

    std_img[np.nonzero(std_ref)] = 0
    noise_variance = (np.sqrt(np.pi / 2) * np.sum(std_img)) / 1000
    return noise_variance

def quantify_stripe_noise(current_frame, dilate_kernel):
    thresh_reference = 20
    thresh_normal = 100
    frame = cv2.cvtColor(current_frame, cv2.COLOR_RGB2GRAY)
    laplace = cv2.Laplacian(frame, cv2.CV_8U)

    frame_ref = cv2.medianBlur(frame, 5)
    laplace_ref = cv2.Laplacian(frame_ref, cv2.CV_8U)

    val = np.uint8(laplace > thresh_normal)
    val_ref = np.uint8(laplace_ref > thresh_reference)
    val_ref = cv2.dilate(val_ref, dilate_kernel)

    val[np.nonzero(val_ref)] = 0

    noise_variance = (np.sqrt(np.pi / 2) * np.sum(val)) / 1000
    return noise_variance

def noise_level_classify(noise_variance, thresh_A, thresh_B, thresh_C):
    if noise_variance <= thresh_A:
        return "A"
    elif thresh_A < noise_variance <= thresh_B:
        return "B"
    elif thresh_B < noise_variance <= thresh_C:
        return "C"
