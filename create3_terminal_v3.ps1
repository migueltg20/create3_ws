$cmd = "cd ~/create3_ws && source install/setup.bash && exec bash -i"
wsl -d Ubuntu-22.04 -- bash -ic $cmd