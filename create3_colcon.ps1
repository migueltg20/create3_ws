$cmd = "cd ~/create3_ws && colcon build && source install/setup.bash && exec bash -i"
wsl -d Ubuntu-22.04 -- bash -ic $cmd