# ROS 2 Tabanlı Sabit Kanatlı İHA Otonom Kontrol Sistemi

Bu klasör, **Ubuntu 22.04**, **ROS 2 Humble**, **PX4 Autopilot SITL** ve **Gazebo** kullanarak sabit kanatlı bir İHA'nın (`gz_rc_cessna`) otonom kalkış ve Offboard rota kontrolünü gerçekleştiren ROS 2 Python paketini (`astron_fixed_wing_ros2`) ve teknik dokümantasyonu içerir.

## Düğüm (Node) ve Topic Yapısı

### 1. `telemetry_subscriber_node` (`telemetry_sub`)
- **Görevi:** PX4'ten gelen canlı uçuş verilerini dinleyerek NED koordinatlarını, yerden yüksekliği (irtifa), yer hızını, motor kilit (`Arm`) ve uçuş modu (`Nav`) bilgilerini terminale raporlar.
- **Abone Olunan Topic'ler:**
  - `/fmu/out/vehicle_local_position_v1` (`px4_msgs/msg/VehicleLocalPosition`)
  - `/fmu/out/vehicle_status_v5` (`px4_msgs/msg/VehicleStatus`)

### 2. `offboard_control_node` (`offboard_ctrl`)
- **Görevi:** 10 Hz döngü hızıyla Offboard sinyalini sürdürür; aracı `ARM` eder, sabit kanatlı İHA için pist kalkışını (`VEHICLE_CMD_NAV_TAKEOFF`) başlatır ve 20 metre irtifa geçildiğinde `OFFBOARD` moda geçerek 50 metre irtifada 120 metre yarıçaplı otonom dairesel yörünge uygular.
- **Yayınlanan Topic'ler:**
  - `/fmu/in/offboard_control_mode` (`px4_msgs/msg/OffboardControlMode`)
  - `/fmu/in/trajectory_setpoint` (`px4_msgs/msg/TrajectorySetpoint`)
  - `/fmu/in/vehicle_command_v1` (`px4_msgs/msg/VehicleCommand`)

## Kurulum ve Çalıştırma Adımları

### Ön Gereksinimler
- Ubuntu 22.04 LTS & ROS 2 Humble
- PX4-Autopilot (Gazebo Sim destekli)
- Micro-XRCE-DDS-Agent & `px4_msgs` paketi

### Paketin Derlenmesi
```bash
cd ~/ws_px4
colcon build --packages-select astron_fixed_wing_ros2
source install/setup.bash
'''
## Çalışan Simülasyon Videosu:
https://github.com/user-attachments/assets/e4937f9c-561c-40c1-8459-9fa04136b7dc

