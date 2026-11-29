from setuptools import find_packages, setup

package_name = 'astron_fixed_wing_ros2'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Ebrar Altuntas',
    maintainer_email='altuntasebrar38@gmail.com',
    description='ASTRON IHA Takimi Sabit Kanatli IHA ROS 2 ve PX4 Otonom Ucus Kontrol Paketi',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'telemetry_sub = astron_fixed_wing_ros2.telemetry_subscriber_node:main',
            'offboard_ctrl = astron_fixed_wing_ros2.offboard_control_node:main',
        ],
    },
)
