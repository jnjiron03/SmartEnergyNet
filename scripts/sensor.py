#!/usr/bin/env python3
"""
=============================================================
 SmartEnergyNet – Simulador de Sensor IoT
 Proyecto Final ASIR · Jorge Noguera Jirón
=============================================================

 Descripción:
   Simula un sensor físico de cuadro eléctrico que mide
   temperatura, humedad y voltaje cada 5 segundos.

   Los datos se envían por dos vías simultáneas:
     1. MQTT  → broker Mosquitto (topic: sensor/mediciones)
     2. HTTP  → InfluxDB 2.7    (bucket: mediciones)

   Desde InfluxDB, Grafana los consume y los muestra
   en tiempo real en el dashboard de SmartEnergyNet.

 Flujo de datos:
   sensor.py → MQTT (1883) → Mosquitto
             → HTTP (8086) → InfluxDB → Grafana (3000)

 Requisitos:
   pip3 install paho-mqtt influxdb-client

 Uso:
   python3 sensor.py

 Notas de seguridad:
   - No subir el token real de InfluxDB al repositorio.
   - En producción, mover las credenciales a un archivo .env
     y leerlas con os.environ o python-dotenv.
=============================================================
"""

import time
import random

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# -------------------------------------------------------------
# CONFIGURACIÓN – MQTT
# Mosquitto está instalado directamente en Ubuntu Server
# (sin contenedor) para reducir la latencia de entrada.
# -------------------------------------------------------------
MQTT_BROKER = "localhost"   # IP del broker; cambiar si se ejecuta en remoto
MQTT_PORT   = 1883          # Puerto por defecto de Mosquitto (sin TLS)
MQTT_TOPIC  = "sensor/mediciones"

# -------------------------------------------------------------
# CONFIGURACIÓN – InfluxDB
# El contenedor influxdb expone el puerto 8086 en el host.
# El token se obtiene con:
#   docker exec -it influxdb influx auth list
#
# ⚠️  Sustituir TU_TOKEN_AQUI por el token real antes de ejecutar.
#     NO subir el token real al repositorio.
# -------------------------------------------------------------
INFLUX_URL    = "http://localhost:8086"
INFLUX_TOKEN  = "TU_TOKEN_AQUI"          # <-- reemplazar con el token real
INFLUX_ORG    = "SmartEnergyNet"
INFLUX_BUCKET = "mediciones"

# -------------------------------------------------------------
# RANGOS DE SIMULACIÓN
# Valores representativos de un cuadro eléctrico real:
#   · Temperatura ambiente del cuadro: 15–35 °C
#   · Humedad relativa interior:       40–90 %
#   · Voltaje de red monofásica:       220–240 V
# -------------------------------------------------------------
TEMP_MIN,    TEMP_MAX    = 15.0,  35.0   # °C
HUMEDAD_MIN, HUMEDAD_MAX = 40.0,  90.0   # %
VOLTAJE_MIN, VOLTAJE_MAX = 220.0, 240.0  # V

INTERVALO_SEGUNDOS = 5  # Frecuencia de envío de datos


# =============================================================
# INICIALIZACIÓN DE CLIENTES
# =============================================================

# -- Cliente MQTT --
mqtt_client = mqtt.Client()
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

# -- Cliente InfluxDB --
# write_options=SYNCHRONOUS garantiza que cada escritura se
# confirma antes de continuar. Evita el error "write_options=None"
# que lanza la librería si se pasa None directamente.
influx_client = InfluxDBClient(
    url=INFLUX_URL,
    token=INFLUX_TOKEN,
    org=INFLUX_ORG
)
write_api = influx_client.write_api(write_options=SYNCHRONOUS)


# =============================================================
# BUCLE PRINCIPAL
# =============================================================

print("Sensor iniciado. Enviando datos cada 5 segundos...")
print(f"  MQTT   → {MQTT_BROKER}:{MQTT_PORT}/{MQTT_TOPIC}")
print(f"  InfluxDB → {INFLUX_URL} | org={INFLUX_ORG} | bucket={INFLUX_BUCKET}")
print("-" * 55)

try:
    while True:
        # -- Generar valores aleatorios del sensor --
        temperatura = round(random.uniform(TEMP_MIN,    TEMP_MAX),    2)
        humedad     = round(random.uniform(HUMEDAD_MIN, HUMEDAD_MAX), 2)
        voltaje     = round(random.uniform(VOLTAJE_MIN, VOLTAJE_MAX), 2)

        # -- Publicar por MQTT --
        payload = f"T={temperatura} H={humedad} V={voltaje}"
        mqtt_client.publish(MQTT_TOPIC, payload)

        # -- Escribir en InfluxDB --
        # Point agrupa los tres campos bajo la medición "sensores".
        # Grafana filtra por field key (temperatura / humedad / voltaje)
        # en sus consultas Flux para construir cada panel del dashboard.
        point = (
            Point("sensores")
            .field("temperatura", temperatura)
            .field("humedad",     humedad)
            .field("voltaje",     voltaje)
        )
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)

        print(f"Enviado: temp={temperatura}°C  hum={humedad}%  volt={voltaje}V")

        time.sleep(INTERVALO_SEGUNDOS)

except KeyboardInterrupt:
    print("\nSimulador detenido por el usuario.")

finally:
    # Cerrar conexiones correctamente al salir
    mqtt_client.disconnect()
    influx_client.close()
    print("Conexiones cerradas. Hasta luego.")
