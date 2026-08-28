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

        # Automatic degradation assessment
        self.forced_state = None
        # Degradation-assessment calibration
        self.mu_reference = self.declare_parameter(
            'mu_reference',
            147.1892
        ).value

        self.entropy_reference = self.declare_parameter(
            'entropy_reference',
            1.8200
        ).value

        self.low_light_threshold = self.declare_parameter(
            'low_light_threshold',
            0.5
        ).value

        self.fog_threshold = self.declare_parameter(
            'fog_threshold',
            0.8
        ).value

        self.get_logger().info(
            "Adaptive Enhancement Node Started"
        )

    def assess_degradation(self, img):

        ycrcb = cv2.cvtColor(
            img,
            cv2.COLOR_BGR2YCrCb
        )

        Y = ycrcb[:, :, 0]

        # Existing luminance statistics
        mu = np.mean(Y)
        sigma = np.std(Y)

        dark = np.min(img, axis=2)
        Davg = np.mean(dark)

        # Convert to grayscale for structural analysis
        gray = cv2.cvtColor(
            img,
            cv2.COLOR_BGR2GRAY
        )

        # 1. Laplacian variance
        laplacian = cv2.Laplacian(
            gray,
            cv2.CV_64F
        )

        lap_var = np.var(laplacian)

        # 2. Edge density
        edges = cv2.Canny(
            gray,
            50,
            150
        )

        edge_density = (
            np.count_nonzero(edges) /
            edges.size
        )

        # 3. Image entropy
        histogram = cv2.calcHist(
            [gray],
            [0],
            None,
            [256],
            [0, 256]
        )

        histogram = histogram.ravel()

        histogram = (
            histogram /
            np.sum(histogram)
        )

        entropy = -np.sum(
            histogram[histogram > 0] *
            np.log2(histogram[histogram > 0])
        )

        # Diagnostic output only
        self.get_logger().info(
            f"Metrics | "
            f"mu={mu:.2f} | "
            f"sigma={sigma:.2f} | "
            f"Davg={Davg:.2f} | "
            f"LapVar={lap_var:.4f} | "
            f"EdgeDensity={edge_density:.6f} | "
            f"Entropy={entropy:.4f}"
        )

        # Normalize illumination and entropy against the
        # calibrated clear-scene reference.
        mu_norm = mu / self.mu_reference
        entropy_norm = entropy / self.entropy_reference

        # Independent degradation assessments.
        low_light_detected = (
            mu_norm < self.low_light_threshold
        )

        fog_detected = (
            entropy_norm < self.fog_threshold
        )

        # Combine the independent assessments into
        # the final environmental state.
        if fog_detected and low_light_detected:
            state = 'FOG_LOW_LIGHT'

        elif fog_detected:
            state = 'FOG'

        elif low_light_detected:
            state = 'LOW_LIGHT'

        else:
            state = 'CLEAR'

        self.get_logger().info(
            f"Assessment | "
            f"mu_norm={mu_norm:.4f} | "
            f"entropy_norm={entropy_norm:.4f} | "
            f"low_light={low_light_detected} | "
            f"fog={fog_detected} | "
            f"State={state}"
        )

        return state

    def enhance(self, img, state):

        # Work in float space to avoid repeated uint8 clipping.
        out = img.astype(np.float32)
        # Preserve clear-scene images without enhancement.
        if state == 'CLEAR':
            return out
        # ---------------------------------------------------------
        # 1. Fog enhancement
        # ---------------------------------------------------------
        if state in ['FOG', 'FOG_LOW_LIGHT']:

            # Mild contrast/brightness correction.
            out = out * 1.15 + 5.0

            # Controlled detail enhancement.
            gray = cv2.cvtColor(
                np.clip(out, 0, 255).astype(np.uint8),
                cv2.COLOR_BGR2GRAY
            )

            lap = cv2.Laplacian(
                gray,
                cv2.CV_32F
            )

            detail = cv2.cvtColor(
                lap,
                cv2.COLOR_GRAY2BGR
            )

            out = out + 0.10 * detail

        # ---------------------------------------------------------
        # 2. Low-light enhancement
        # ---------------------------------------------------------
        if state in ['LOW_LIGHT', 'FOG_LOW_LIGHT']:

            # Gamma correction brightens dark regions without
            # forcing the entire histogram across 0-255.
            gamma = 0.65

            normalized = np.clip(
                out / 255.0,
                0.0,
                1.0
            )

            out = (
                np.power(
                    normalized,
                    gamma
                ) * 255.0
            )

        # ---------------------------------------------------------
        # 3. Controlled local contrast enhancement
        # ---------------------------------------------------------
        lab = cv2.cvtColor(
            np.clip(out, 0, 255).astype(np.uint8),
            cv2.COLOR_BGR2LAB
        )

        l, a, b = cv2.split(lab)

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        l = clahe.apply(l)

        lab = cv2.merge(
            (l, a, b)
        )

        out = cv2.cvtColor(
            lab,
            cv2.COLOR_LAB2BGR
        ).astype(np.float32)

        # ---------------------------------------------------------
        # 4. Final safety clipping
        # ---------------------------------------------------------
        out = np.clip(
            out,
            0,
            255
        )

        return out

    def image_callback(self, msg):

        frame = self.bridge.imgmsg_to_cv2(
            msg,
            desired_encoding='bgr8'
        )

        state = (
            self.forced_state
            if self.forced_state
            else self.assess_degradation(frame)
        )

        enhanced = self.enhance(
            frame,
            state
        )

        enhanced = np.clip(
            enhanced,
            0,
            255
        ).astype(np.uint8)

        self.get_logger().info(
            f"State: {state} | "
            f"Enhanced min/max: "
            f"{enhanced.min()} / "
            f"{enhanced.max()}"
        )

        out_msg = self.bridge.cv2_to_imgmsg(
            enhanced,
            encoding='bgr8'
        )

        # Preserve the original image timestamp and frame information
        out_msg.header = msg.header

        self.pub.publish(out_msg)


def main(args=None):

    rclpy.init(args=args)

    node = AdaptiveEnhancementNode()

    rclpy.spin(node)

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()
