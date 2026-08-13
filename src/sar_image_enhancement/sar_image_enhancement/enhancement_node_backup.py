import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np


class AdaptiveEnhancementNode(Node):

    def __init__(self):
        super().__init__('adaptive_enhancement_node')

        self.bridge = CvBridge()

        self.sub = self.create_subscription(
            Image,
            '/sar_drone/front_camera/image_raw',
            self.image_callback,
            10
        )

        self.pub = self.create_publisher(
            Image,
            '/sar_drone/enhanced_image',
            10
        )

        # Force environment state for experiments
        self.forced_state = 'FOG_LOW_LIGHT'  # set to None for auto mode

        self.get_logger().info("Adaptive Enhancement Node Started")

    def assess_degradation(self, img):
        ycrcb = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
        Y = ycrcb[:, :, 0]

        mu = np.mean(Y)
        sigma = np.std(Y)
        dark = np.min(img, axis=2)
        Davg = np.mean(dark)

        if mu < 80 and Davg > 110:
            return 'FOG_LOW_LIGHT'
        elif mu < 80:
            return 'LOW_LIGHT'
        elif Davg > 110 and sigma < 50:
            return 'FOG'
        else:
            return 'CLEAR'

    def enhance(self, img, state):
        out = img.astype(np.float32)

        # Fog-specific enhancement
        if state in ['FOG', 'FOG_LOW_LIGHT']:
            out = cv2.convertScaleAbs(out, alpha=1.3, beta=10)

            gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
            grad = cv2.Laplacian(gray, cv2.CV_32F)
            grad = cv2.convertScaleAbs(grad)

            out = cv2.addWeighted(
                out, 1.0,
                cv2.cvtColor(grad, cv2.COLOR_GRAY2BGR), 0.25,
                0
            )

        # Low-light enhancement
        if state in ['LOW_LIGHT', 'FOG_LOW_LIGHT']:
            hsv = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_BGR2HSV)
            h, s, v = cv2.split(hsv)
            v = cv2.equalizeHist(v)
            hsv = cv2.merge((h, s, v))
            out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR).astype(np.float32)

        # CLAHE for local contrast
        lab = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        lab = cv2.merge((l, a, b))
        out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

        return out

    def image_callback(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        state = self.forced_state if self.forced_state else self.assess_degradation(frame)
        enhanced = self.enhance(frame, state)

        enhanced = np.clip(enhanced, 0, 255).astype(np.uint8)

        self.get_logger().info(
            f"State: {state} | Enhanced min/max: {enhanced.min()} / {enhanced.max()}"
        )

        out_msg = self.bridge.cv2_to_imgmsg(enhanced, encoding='bgr8')
        self.pub.publish(out_msg)


def main(args=None):
    rclpy.init(args=args)
    node = AdaptiveEnhancementNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

