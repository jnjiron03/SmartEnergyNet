# ⚡ SmartEnergyNet

> **Sistema de Monitorización y Control en Red para un Cuadro Eléctrico**  
> Proyecto Fin de Ciclo · Grado Superior ASIR · CESUR

**Autor:** Jorge Noguera Jirón  
**Tutor:** Víctor Santos Gutiérrez

---

## 📌 Descripción

SmartEnergyNet es un sistema IoT diseñado para la **monitorización y análisis del consumo energético en tiempo real** sobre una infraestructura de red virtualizada. El sistema recoge datos de temperatura, humedad y voltaje a través de sensores simulados, los almacena en una base de datos de series temporales y los visualiza en un dashboard accesible desde cualquier navegador.

Todo el entorno se despliega en **GNS3** sin necesidad de hardware físico, utilizando pfSense, Docker y un stack de servicios IoT estándar en el sector.

---

## 🏗️ Arquitectura del sistema

```
               ┌─────────────────────────────────────────────┐
               │               CLOUD / Internet               │
               └──────────────────┬──────────────────────────┘
                                  │
                         ┌────────▼────────┐
                         │  Firewall/Router │
                         │    pfSense       │
                         │  WAN: DHCP       │
                         │  LAN: Trunk      │
                         │  (802.1Q)        │
                         └────────┬────────┘
                                  │ Trunk 802.1Q (VLAN 10/20/30)
                         ┌────────▼────────┐
                         │  Switch Cisco   │
                         │     IOU L2      │
                         └──┬──────┬───┬───┘
                            │      │   │
               ┌────────────▼┐  ┌──▼───▼──────┐  ┌───────────▼──┐
               │  VLAN 10    │  │  VLAN 20     │  │  VLAN 30     │
               │  IOT        │  │  SERVERS     │  │  ADMIN       │
               │192.168.10.x │  │192.168.20.x  │  │192.168.30.x  │
               │             │  │              │  │              │
               │ Sensores /  │  │Ubuntu Server │  │ Equipo       │
               │ Dispositivos│  │192.168.20.54 │  │ Admin (SSH/  │
               │    IoT      │  │              │  │ Web GUI)     │
               └─────────────┘  │ Mosquitto    │  └──────────────┘
                                │ InfluxDB 2.7 │
                                │ Grafana      │
                                └──────────────┘
```

### Segmentación de red

| Zona | VLAN | Red | Gateway | Acceso a Internet | Descripción |
|------|------|-----|---------|:-----------------:|-------------|
| IoT | 10 | 192.168.10.0/24 | 192.168.10.1 | ❌ | Dispositivos con menor nivel de confianza |
| Servidores | 20 | 192.168.20.0/24 | 192.168.20.1 | ✅ | Servidor central con todos los servicios |
| Administración | 30 | 192.168.30.0/24 | 192.168.30.1 | ✅ | Acceso total a todos los recursos |

---

## 🛠️ Stack tecnológico

### Infraestructura de red
| Herramienta | Versión | Función |
|-------------|---------|---------|
| GNS3 | Latest | Simulador de red virtualizado |
| pfSense | CE | Firewall, router inter-VLAN y NAT |
| Cisco IOU | L2 | Switch con soporte 802.1Q trunk |

### Servicios IoT (Ubuntu Server 22.04 LTS)
| Herramienta | Versión | Función |
|-------------|---------|---------|
| Docker + Compose | Latest | Orquestación de contenedores |
| Eclipse Mosquitto | Latest | Broker MQTT (puerto 1883) |
| InfluxDB | 2.7 | Base de datos de series temporales (puerto 8086) |
| Grafana | Latest | Dashboard de visualización (puerto 3000) |

### Desarrollo
| Herramienta | Versión | Función |
|-------------|---------|---------|
| Python | 3.x | Simulador de sensor IoT |
| paho-mqtt | Latest | Publicación de datos vía MQTT |
| influxdb-client | Latest | Escritura directa en InfluxDB |

---

## 📁 Estructura del repositorio

```
SmartEnergyNet/
├── README.md
├── docs/
│   └── Entrega_proyecto_ASIR_Jorge_Noguera_Jiron.pdf   ← Memoria completa
├── scripts/
│   └── sensor.py                                        ← Simulador IoT
├── config/
│   ├── docker-compose.yml                               ← Servicios InfluxDB + Grafana
│   ├── pfsense/
│   │   └── pfsense-config-notes.md                     ← VLANs, reglas firewall y NAT
│   └── switch/
│       └── switch-iou-config.txt                        ← Comandos Cisco IOU
└── capturas/                                            ← Evidencias del desarrollo
```

---

## 🚀 Despliegue

### Requisitos previos

- GNS3 con pfSense y Switch IOU configurados según `config/pfsense/` y `config/switch/`
- Ubuntu Server 22.04 LTS con Docker y Docker Compose instalados
- Python 3 con las dependencias del simulador

### 1. Levantar los servicios Docker

```bash
cd config/
docker compose up -d
docker ps
```

Verificar que los contenedores `influxdb` y `grafana` aparecen en estado **Up**.

### 2. Obtener el token de InfluxDB

```bash
docker exec -it influxdb influx auth list
```

Copiar el token generado — se necesita en el paso siguiente.

### 3. Configurar y ejecutar el simulador

Editar `scripts/sensor.py` y reemplazar `TU_TOKEN_AQUI` con el token obtenido:

```python
INFLUX_TOKEN = "pegar_token_aquí"
```

Instalar dependencias y ejecutar:

```bash
pip3 install paho-mqtt influxdb-client
python3 scripts/sensor.py
```

El simulador enviará datos cada **5 segundos** con lecturas aleatorias de temperatura (15–35 °C), humedad (40–90 %) y voltaje (220–240 V).

### 4. Acceder al dashboard de Grafana

Abrir en el navegador desde la VLAN 30 (Admin):

```
http://192.168.20.54:3000
```

Credenciales por defecto: `admin / admin`

Configurar la fuente de datos InfluxDB:
- **Query language:** Flux
- **URL:** `http://influxdb:8086`
- **Organización:** SmartEnergyNet
- **Bucket:** mediciones
- **Token:** (el obtenido en el paso 2)

---

## 🔒 Política de seguridad (Firewall pfSense)

El sistema aplica el **principio de mínimo privilegio** mediante reglas por interfaz:

| Interfaz | Regla | Justificación |
|----------|-------|---------------|
| VLAN 10 – IoT | Solo HTTP/HTTPS al servidor 192.168.20.54 | Aislamiento de dispositivos con menor confianza |
| VLAN 20 – Servers | Salida controlada a WAN | Los servicios necesitan actualizaciones |
| VLAN 30 – Admin | Acceso total (Pass any → any) | Red de gestión con privilegios elevados |
| WAN | Bloqueo de todo el tráfico entrante | Configuración por defecto pfSense |

> ⚠️ **Nota de seguridad:** El token de InfluxDB y las contraseñas de los servicios **no deben subirse al repositorio**. Usar variables de entorno o un archivo `.env` (incluido en `.gitignore`).

---

## 📊 Pruebas realizadas

| Prueba | Resultado |
|--------|:---------:|
| VLAN 20 – ping gateway 192.168.20.1 | ✅ |
| VLAN 20 – ping 8.8.8.8 (Internet) | ✅ |
| VLAN 30 – ping gateway 192.168.30.1 | ✅ |
| VLAN 30 – ping 8.8.8.8 (Internet) | ✅ |
| VLAN 10 – ping gateway 192.168.10.1 | ✅ |
| VLAN 10 – ping 8.8.8.8 (bloqueado) | ✅ esperado |
| Mosquitto – pub/sub local | ✅ |
| InfluxDB – escritura y consulta Flux | ✅ |
| Grafana – dashboard en tiempo real | ✅ |
| Pipeline completo sensor → Grafana | ✅ latencia < 5 s |

---

## 🔮 Mejoras futuras

- [ ] Autenticación en Mosquitto con usuarios y contraseñas
- [ ] Externalizar credenciales a archivo `.env`
- [ ] Introducir **Telegraf** como agente colector (pila TICK completa)
- [ ] Añadir **Node-RED** como capa de procesamiento previo al almacenamiento
- [ ] Configurar alertas en Grafana con notificaciones por correo o Slack

---

## 📄 Documentación

La memoria completa del proyecto, incluyendo diagramas UML, evidencias de desarrollo, errores detectados y conclusiones, está disponible en:

📎 [`docs/Entrega_proyecto_ASIR_Jorge_Noguera_Jiron.pdf`](docs/Entrega_proyecto_ASIR_Jorge_Noguera_Jiron.pdf)

---

## 📚 Bibliografía principal

- [pfSense Documentation – Netgate](https://docs.netgate.com/pfsense/en/latest/)
- [InfluxDB 2.x Documentation – InfluxData](https://docs.influxdata.com/influxdb/v2/)
- [Grafana Documentation – Grafana Labs](https://grafana.com/docs/grafana/latest/)
- [Eclipse Mosquitto](https://mosquitto.org/documentation/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

---

<div align="center">

**CESUR · Administración de Sistemas Informáticos y Redes**  
Proyecto Fin de Ciclo · Jorge Noguera Jirón · 2025

</div>
