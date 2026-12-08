$cmd = "cd ~/create3_ws && source install/setup.bash && ros2 launch mi_create3 create3_realsense_mapping.launch.py && exec bash -i"
wsl -d Ubuntu-22.04 -- bash -ic $cmd