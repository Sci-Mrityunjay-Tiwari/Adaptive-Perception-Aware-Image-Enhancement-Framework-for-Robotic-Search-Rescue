#!/usr/bin/env python3

import os
import argparse

import cv2
import rclpy

from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

import message_filters


class PairedDatasetRecorder(Node):

    def __init__(self, condition, output_root, num_pairs):

        super().__init__('paired_dataset_recorder')

        self.condition = condition
        self.output_root = os.path.expanduser(output_root)
        self.num_pairs = num_pairs

        self.bridge = CvBridge()
        self.saved_pairs = 0

        self.raw_dir = os.path.join(
            self.output_root,
            condition,
            'raw'
        )

        self.adaptive_dir = os.path.join(
            self.output_root,
            condition,
            'adaptive'
        )

        os.makedirs(self.raw_dir, exist_ok=True)
        os.makedirs(self.adaptive_dir, exist_ok=True)

        self.raw_sub = message_filters.Subscriber(
            self,
            Image,
            '/sar_drone/front_camera/image_raw'
        )

        self.adaptive_sub = message_filters.Subscriber(
            self,
            Image,
            '/sar_drone/enhanced_image'
        )

        self.sync = message_filters.ApproximateTimeSynchronizer(
            [self.raw_sub, self.adaptive_sub],
            queue_size=20,
            slop=0.05
        )

        self.sync.registerCallback(
            self.image_callback
        )

        self.get_logger().info(
            'Paired Dataset Recorder Started'
        )

        self.get_logger().info(
            f'Condition: {condition}'
        )

        self.get_logger().info(
            f'Target pairs: {num_pairs}'
        )

        self.get_logger().info(
            f'Output: {self.output_root}'
        )

    def image_callback(self, raw_msg, adaptive_msg):

        if self.saved_pairs >= self.num_pairs:
            return

        try:
            raw_image = self.bridge.imgmsg_to_cv2(
                raw_msg,
                desired_encoding='bgr8'
            )

            adaptive_image = self.bridge.imgmsg_to_cv2(
                adaptive_msg,
                desired_encoding='bgr8'
            )

        except Exception as exc:

            self.get_logger().error(
                f'Image conversion failed: {exc}'
            )

            return

        if raw_image.shape != adaptive_image.shape:

            self.get_logger().warn(
                'Raw and adaptive image dimensions differ. '
                'Pair discarded.'
            )

            return

        frame_number = self.saved_pairs + 1

        filename = f'frame_{frame_number:03d}.png'

        raw_path = os.path.join(
            self.raw_dir,
            filename
        )

        adaptive_path = os.path.join(
            self.adaptive_dir,
            filename
        )

        raw_ok = cv2.imwrite(
            raw_path,
            raw_image
        )

        adaptive_ok = cv2.imwrite(
            adaptive_path,
            adaptive_image
        )

        if not raw_ok or not adaptive_ok:

            self.get_logger().error(
                f'Failed to save pair {frame_number}'
            )

            return

        self.saved_pairs += 1

        self.get_logger().info(
            f'Saved pair '
            f'{self.saved_pairs}/{self.num_pairs}: '
            f'{filename}'
        )

        if self.saved_pairs >= self.num_pairs:

            self.get_logger().info(
                'Target number of image pairs reached.'
            )

            self.get_logger().info(
                'Recorder will shut down.'
            )

            raise SystemExit


def main(args=None):

    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--condition',
        required=True,
        choices=[
            'clear',
            'fog',
            'lowlight',
            'fog_lowlight'
        ]
    )

    parser.add_argument(
        '--output',
        default='~/sar_ws/data_final_v2'
    )

    parser.add_argument(
        '--pairs',
        type=int,
        default=30
    )

    parsed_args = parser.parse_args()

    rclpy.init(args=args)

    node = PairedDatasetRecorder(
        condition=parsed_args.condition,
        output_root=parsed_args.output,
        num_pairs=parsed_args.pairs
    )

    try:
        rclpy.spin(node)

    except (KeyboardInterrupt, SystemExit):

        pass

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
