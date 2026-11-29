### 2. Dosya: `02_ros2_fixed_wing_autonomous_control/sistem_mimarisi.md`

```markdown
# Sabit Kanatlı İHA Otonom Kontrol Sistem Mimarisi

Bu doküman, **PX4 Autopilot (SITL)**, **Gazebo**, **Micro-XRCE-DDS** ve **ROS 2 Humble** tabanlı sabit kanatlı İHA otonom kontrol sisteminin veri akışını ve düğüm (node) yapısını açıklamaktadır.

## Sistem Veri Akış Diyagramı

```mermaid
flowchart LR
    subgraph SIM["Simülasyon Ortamı"]
        GZ["Gazebo Sim<br/>(rc_cessna Sabit Kanat Modeli)"]
        PX4["PX4 Autopilot SITL<br/>(uORB & Uçuş Kontrolcüsü)"]
        GZ <-->|"Sensör Verileri & Aktüatör Komutları"| PX4
    end

    subgraph BRIDGE["İletişim Köprüsü"]
        AGENT["Micro-XRCE-DDS Agent<br/>(UDP Port: 8888)"]
    end

    subgraph ROS2["ROS 2 Humble (astron_fixed_wing_ros2)"]
        SUB["telemetry_subscriber_node<br/>(Telemetri Dinleyici)"]
        PUB["offboard_control_node<br/>(Otonom Rota & Offboard Kontrol)"]
    end

    PX4 <-->|"uXRCE-DDS Client"| AGENT

    AGENT -->|"/fmu/out/vehicle_local_position_v1<br/>/fmu/out/vehicle_status_v5"| SUB
    AGENT -->|"/fmu/out/vehicle_local_position_v1"| PUB

    PUB -->|"/fmu/in/offboard_control_mode<br/>/fmu/in/trajectory_setpoint<br/>/fmu/in/vehicle_command_v1"| AGENT
