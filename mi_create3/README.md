# Create 3 con RGB-D, RTAB-Map y Nav2

La simulación usa la cámara del modelo actual, sin ampliar su campo de visión.
RTAB-Map construye `/map` a partir de RGB y profundidad registrados; Nav2
utiliza ese mapa y nubes de profundidad para evitar obstáculos. El EKF
fusiona velocidades de ruedas, giro e inclinación de la IMU.

## Instalación y lanzamiento

En ROS 2 Humble, instala las dependencias declaradas en `package.xml`, por
ejemplo con `rosdep`, y compila también la descripción del Create 3. Se
necesita el resto de paquetes de `create3_sim` ya disponible en el workspace:

```bash
cd ~/create3_ws
source /opt/ros/humble/setup.bash
rosdep install --from-paths src/mi_create3 --ignore-src -r -y
colcon build --packages-select irobot_create_description mi_create3 --symlink-install
source install/setup.bash
ros2 launch mi_create3 create3_realsense_mapping.launch.py
```

Para ejecutar sin las ventanas de Gazebo y RViz:

```bash
ros2 launch mi_create3 create3_realsense_mapping.launch.py \
  use_gazebo_gui:=false mapping_rviz:=false
```

También se pueden ejecutar `mapear.launch.py` y después `navegar.launch.py`
con la simulación ya iniciada. Debe estar ejecutándose el modelo actualizado:
el controlador de ruedas no puede publicar `odom -> base_link` a la vez que
el EKF. En otro robot o simulador hay que desactivar ese TF en su controlador.
Nav2 espera a recibir un mapa con espacio libre, una nube de profundidad
reciente y no vacía, las nubes segmentadas, odometría de ruedas e IMU
recientes y válidas, y la transformación `map -> base_link`. Si espera
indefinidamente, comprueba los avisos y que la cámara vea geometría válida;
puede ser necesario girar lentamente el robot para obtener un primer mapa.

## Datos y transformaciones

* `/odom`: odometría de ruedas original, usada por el EKF y el Create 3.
* `/imu/with_covariance`: IMU para el EKF. Si una covarianza de orientación
  o velocidad angular llega toda a ceros, se usa la varianza de partida de
  `config/ekf.yaml` y se muestra un aviso. No sustituye una calibración;
  cambia el YAML y reinicia el mapeo para aplicar otros valores. El cálculo
  requiere orientación de inclinación válida y estable en la IMU.
* `/odometry/filtered` y `odom -> base_link`: salida del EKF.
* `map -> odom` y `/map`: salida de RTAB-Map. Sus datos RGB-D deben estar
  registrados y compartir calibración; esto se cumple para la cámara simulada,
  pero debe comprobarse con una cámara real.
* `/camera/depth/points_nav`: nube reducida de la cámara. Se separa en
  `/camera/depth/ground` para despejar espacio y `/camera/depth/obstacles`
  para marcar obstáculos en ambos costmaps. Se usa una altura de suelo de
  2 cm y un límite superior de 1,5 m respecto a la base nivelada; ajústalos
  para el sensor y el entorno reales. Los costmaps consideran caducada la
  observación si las nubes dejan de llegar durante un segundo, pero una nube
  vacía no garantiza que el espacio esté libre.

La base de datos se guarda en `~/.ros/mi_create3_rtabmap.db` y **se borra al
arrancar** (`delete_db_on_start:=true`), porque los mapas de celdas se guardan
en ella y conservarían errores de ejecuciones anteriores. Para conservar el
mapa usa `delete_db_on_start:=false`, o para otro archivo:

```bash
ros2 launch mi_create3 create3_realsense_mapping.launch.py \
  database_path:=/ruta/absoluta/nuevo_mapa.db
```

Comprueba los datos durante la ejecución:

```bash
ros2 topic hz /imu/with_covariance
ros2 topic hz /odometry/filtered
ros2 topic hz /camera/depth/points_nav
ros2 run tf2_ros tf2_echo map base_link
```

## Limitaciones de seguridad

La cámara solo observa hacia delante y tiene zonas ciegas laterales y
traseras; los obstáculos demasiado bajos, cercanos, transparentes o fuera de
su alcance pueden no detectarse. Nav2 puede ejecutar recuperaciones que
incluyen giros y marcha atrás. No uses esta configuración como única medida
de seguridad en un robot real: requiere sensores y protecciones adicionales,
calibración y pruebas supervisadas. No desactives los reflejos de seguridad
del Create 3.

El planificador no atraviesa espacio desconocido; para dar una meta puede ser
necesario mapear antes el camino. El EKF no elimina toda la deriva y
RTAB-Map depende de encontrar detalles visuales fiables y de posibles
cierres de bucle; ninguno garantiza un mapa correcto.

El modelo actual mantiene el FOV elegido y filtra profundidades menores de
0,28 m. Ese alcance no representa necesariamente una Astra real: consulta
la ficha de tu variante y ajusta `min_depth` en el launch y `Grid/RangeMin`
en ambas secciones de `config/rtabmap.yaml`. El modelo simulado tampoco
reproduce por sí solo el ruido ni la calibración de una cámara real.
