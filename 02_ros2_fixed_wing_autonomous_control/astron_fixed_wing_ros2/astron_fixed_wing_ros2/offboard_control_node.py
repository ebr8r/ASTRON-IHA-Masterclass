import math
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from px4_msgs.msg import OffboardControlMode, TrajectorySetpoint, VehicleCommand, VehicleLocalPosition


class FixedWingOffboardControl(Node):
    def __init__(self):
        super().__init__('offboard_control_node')

        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )

        self.offboard_mode_pub = self.create_publisher(
            OffboardControlMode, '/fmu/in/offboard_control_mode', qos_profile)
        self.trajectory_pub = self.create_publisher(
            TrajectorySetpoint, '/fmu/in/trajectory_setpoint', qos_profile)
        self.vehicle_command_pub = self.create_publisher(
            VehicleCommand, '/fmu/in/vehicle_command_v1', qos_profile)

        self.local_pos_sub = self.create_subscription(
            VehicleLocalPosition, '/fmu/out/vehicle_local_position_v1', self.pos_callback, qos_profile)

        self.current_z = 0.0
        self.counter = 0
        self.offboard_started = False
        self.angle = 0.0

        self.timer = self.create_timer(0.1, self.timer_callback)
        self.get_logger().info('ASTRON Sabit Kanat Otonom Kontrol Node baslatildi.')

    def pos_callback(self, msg: VehicleLocalPosition):
        self.current_z = msg.z

    def publish_vehicle_command(self, command, **params):
        msg = VehicleCommand()
        msg.command = command
        msg.param1 = float(params.get('param1', 0.0))
        msg.param2 = float(params.get('param2', 0.0))
        msg.param5 = float(params.get('param5', float('nan')))
        msg.param6 = float(params.get('param6', float('nan')))
        msg.param7 = float(params.get('param7', 0.0))
        msg.target_system = 1
        msg.target_component = 1
        msg.source_system = 1
        msg.source_component = 1
        msg.from_external = True
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.vehicle_command_pub.publish(msg)

    def publish_offboard_control_heartbeat(self):
        msg = OffboardControlMode()
        msg.position = True
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.offboard_mode_pub.publish(msg)

    def publish_trajectory_setpoint(self):
        radius = 120.0
        target_alt = -50.0
        target_x = radius * math.cos(self.angle)
        target_y = radius * math.sin(self.angle)

        msg = TrajectorySetpoint()
        msg.position = [float(target_x), float(target_y), float(target_alt)]
        msg.yaw = float(self.angle + math.pi / 2.0)
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.trajectory_pub.publish(msg)
        self.angle += 0.015

    def timer_callback(self):
        self.publish_offboard_control_heartbeat()
        self.publish_trajectory_setpoint()

        if self.counter == 10:
            self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, param1=1.0)
            self.get_logger().info('1/3 -> ARM komutu gonderildi!')

        elif self.counter == 20:
            self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_TAKEOFF, param1=15.0, param7=528.0)
            self.get_logger().info('2/3 -> Sabit Kanat TAKEOFF komutu gonderildi!')

        if -self.current_z > 20.0 and not self.offboard_started:
            self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_DO_SET_MODE, param1=1.0, param2=6.0)
            self.offboard_started = True
            self.get_logger().info('3/3 -> 20m irtifa gecildi! ROS 2 OFFBOARD kontrolune gecildi!')

        self.counter += 1


def main(args=None):
    rclpy.init(args=args)
    node = FixedWingOffboardControl()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
