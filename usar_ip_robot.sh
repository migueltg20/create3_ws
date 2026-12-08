#!/bin/bash
# ============================================================
#  Configura Fast DDS para hablar con el Create 3 por UNICAST
#  (sin multicast) Y a la vez con los programas de este PC
#  (driver Marvelmind, EKF, echo, RViz...). Uso, dentro de Ubuntu:
#    bash /mnt/c/Users/illor/Desktop/usar_ip_robot.sh IP_DEL_ROBOT
# ============================================================
set -e
IP="$1"
if [ -z "$IP" ]; then
  echo "Falta la IP del robot. Ejemplo:"
  echo "  bash /mnt/c/Users/TU_USUARIO/Desktop/usar_ip_robot.sh 10.11.50.123"
  exit 1
fi

XML="$HOME/fastdds_robot.xml"
cat > "$XML" <<XMLEOF
<?xml version="1.0" encoding="UTF-8" ?>
<profiles xmlns="http://www.eprosima.com/XMLSchemas/fastRTPS_Profiles">
  <!-- Transporte UDP que prueba hasta 32 programas ROS por cada IP
       (por defecto solo prueba 4 y con varios nodos no se ven) -->
  <transport_descriptors>
    <transport_descriptor>
      <transport_id>udp_robot_y_pc</transport_id>
      <type>UDPv4</type>
      <maxInitialPeersRange>32</maxInitialPeersRange>
    </transport_descriptor>
  </transport_descriptors>

  <participant profile_name="unicast_create3" is_default_profile="true">
    <rtps>
      <userTransports>
        <transport_id>udp_robot_y_pc</transport_id>
      </userTransports>
      <useBuiltinTransports>false</useBuiltinTransports>
      <builtin>
        <metatrafficUnicastLocatorList>
          <locator/>
        </metatrafficUnicastLocatorList>
        <initialPeersList>
          <!-- El robot -->
          <locator>
            <udpv4>
              <address>${IP}</address>
            </udpv4>
          </locator>
          <!-- Este mismo PC (driver Marvelmind, EKF, RViz...) -->
          <locator>
            <udpv4>
              <address>127.0.0.1</address>
            </udpv4>
          </locator>
        </initialPeersList>
      </builtin>
    </rtps>
  </participant>
</profiles>
XMLEOF

# Quitar configuracion anterior y anadir la nueva al .bashrc
sed -i '/FASTRTPS_DEFAULT_PROFILES_FILE/d' ~/.bashrc
echo "export FASTRTPS_DEFAULT_PROFILES_FILE=$XML" >> ~/.bashrc

echo "Perfil creado en $XML apuntando al robot $IP y a este PC"
echo "Ahora CIERRA todas las terminales de Ubuntu y abre otras nuevas."
echo "Prueba:  ros2 topic list --no-daemon --spin-time 5"
