import cv2
import numpy as np

import os

os.chdir(r'C:\data\uva\registration_test')


class ImageRegistrator:

    def __init__(self, gabor_path: str, whole_field_path: str):
        self.gb_path: str = gabor_path
        self.wf_path: str = whole_field_path

        self.gb_img = cv2.imread(gabor_path)
        self.wf_img = cv2.imread(whole_field_path)

    def register(self):
        gb_keypoints, gb_descriptors = self.feature_extractor(self.gb_img)
        wf_keypoints, wf_descriptors = self.feature_extractor(self.wf_img)

        matched_descriptors = self.matcher(gb_descriptors, wf_descriptors)

        valid_matches = [
            m for m in matched_descriptors
            if m.queryIdx < len(gb_keypoints) and m.trainIdx < len(wf_keypoints)
        ]

        if not valid_matches:
            raise ValueError("No valid matches found. Check the descriptors and matcher.")

        gb_pts = np.float32([gb_keypoints[m.queryIdx].pt for m in valid_matches]).reshape(-1, 1, 2)
        wf_pts = np.float32([wf_keypoints[m.trainIdx].pt for m in valid_matches]).reshape(-1, 1, 2)

        matrix, mask = cv2.findHomography(gb_pts, wf_pts, cv2.RANSAC, 5.0)

        wf_shape = self.wf_img.shape
        warped_img = cv2.warpPerspective(self.gb_img, matrix, (wf_shape[0], wf_shape[1]))

        cv2.imshow('Gabor Image', self.gb_img)
        # cv2.imshow('Warped Image', warped_img)
        cv2.imshow('Whole field Image', self.wf_img)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        # gb_pts = np.float32([gb_keypoints[m.queryIdx].pt for m in valid_matches])
        # wf_pts = np.float32([wf_keypoints[m.trainIdx].pt for m in valid_matches])
        #
        # x_min = int(min(wf_pts[:, 0]))
        # x_max = int(max(wf_pts[:, 0]))
        # y_min = int(min(wf_pts[:, 1]))
        # y_max = int(max(wf_pts[:, 1]))
        #
        # x_min = max(0, x_min)
        # y_min = max(0, y_min)
        # x_max = min(self.wf_img.shape[1], x_max)
        # y_max = min(self.wf_img.shape[0], y_max)
        #
        # width = x_max - x_min
        # height = y_max - y_min
        #
        # resized_gb_img = cv2.resize(self.gb_img, (width, height), interpolation=cv2.INTER_LINEAR)
        #
        # output_img = np.zeros_like(self.wf_img)
        #
        # output_img[y_min:y_max, x_min:x_max] = resized_gb_img
        #
        # import matplotlib.pyplot as plt
        # import matplotlib.patches as patches
        #
        # plt.figure(figsize=(18, 6))
        #
        # plt.subplot(1, 3, 1)
        # plt.title('Gabor Image')
        # plt.imshow(cv2.cvtColor(self.gb_img, cv2.COLOR_BGR2RGB))
        # plt.axis('off')
        #
        # plt.subplot(1, 3, 2)
        # plt.title('Resized and Placed Image')
        # plt.imshow(cv2.cvtColor(output_img, cv2.COLOR_BGR2RGB))
        # plt.axis('off')
        #
        # plt.subplot(1, 3, 3)
        # plt.title('Whole Field Image')
        # plt.imshow(cv2.cvtColor(self.wf_img, cv2.COLOR_BGR2RGB))
        # ax = plt.gca()
        #
        # rect = patches.Rectangle((x_min, y_min), width, height, linewidth=2, edgecolor='r', facecolor='none')
        # ax.add_patch(rect)
        #
        # plt.axis('off')
        # plt.tight_layout()
        # plt.savefig('registration_test.png')
        # plt.show()

    @staticmethod
    def feature_extractor(img):

        orb = cv2.ORB_create()

        keypoints, descriptors = orb.detectAndCompute(img, None)

        return keypoints, descriptors

    @staticmethod
    def matcher(gb_descriptors, wf_descriptors):
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = bf.match(gb_descriptors, wf_descriptors)
        return sorted(matches, key=lambda x: x.distance)

# %%


registrator = ImageRegistrator(
    gabor_path=r'C:\data\uva\20240813\13-Aug-2024\Snapshot_3.png',
    whole_field_path=r'C:\data\uva\20240813\13-Aug-2024_2\Snapshot_1.png'
)

registrator.register()
