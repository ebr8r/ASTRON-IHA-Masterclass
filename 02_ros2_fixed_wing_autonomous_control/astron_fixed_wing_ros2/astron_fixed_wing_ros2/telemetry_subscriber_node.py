import math
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from px4_msgs.msg import VehicleLocalPosition, VehicleStatus


class TelemetrySubscriberNode(Node):
    def __init__(self):
        super().__init__('telemetry_subscriber_node')

        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )

        self.position_sub = self.create_subscription(
            VehicleLocalPosition,
            '/fmu/out/vehicle_local_position_v1',
            self.position_callback,
            qos_profile
        )

        self.status_sub = self.create_subscription(
            VehicleStatus,
            '/fmu/out/vehicle_status_v5',
            self.status_callback,
            qos_profile
        )

        self.nav_state = 0
        self.arming_state = 0
        self.counter = 0
        self.get_logger().info('ASTRON Telemetri Subscriber baslatildi. Canli veriler dinleniyor...')

    def status_callback(self, msg: VehicleStatus):
        self.nav_state = msg.nav_state
        self.arming_state = msg.arming_state

    def position_callback(self, msg: VehicleLocalPosition):
        self.counter += 1
        if self.counter % 25 == 0:
            altitude_m = -msg.z
            ground_speed = math.sqrt(msg.vx**2 + msg.vy**2)
            self.get_logger().info(
                f'[TELEMETRI] Konum (X:{msg.x:.1f}m, Y:{msg.y:.1f}m) | '
                f'Irtifa: {altitude_m:.1f}m | Yer Hizi: {ground_speed:.1f} m/s | '
                f'Arm: {self.arming_state} | Mod: {self.nav_state}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = TelemetrySubscriberNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
