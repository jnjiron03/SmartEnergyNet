# 🔥 Configuración pfSense – SmartEnergyNet

Documento de referencia con toda la configuración aplicada a pfSense en el proyecto SmartEnergyNet.  
Entorno: **GNS3** · pfSense Community Edition

---

## 📋 Índice

1. [Interfaces y asignación](#1-interfaces-y-asignación)
2. [VLANs creadas](#2-vlans-creadas)
3. [Servidor DHCP por interfaz](#3-servidor-dhcp-por-interfaz)
4. [Reglas de Firewall](#4-reglas-de-firewall)
5. [Configuración NAT (Modo Híbrido)](#5-configuración-nat-modo-híbrido)
6. [Acceso a la interfaz web](#6-acceso-a-la-interfaz-web)
7. [Errores y soluciones](#7-errores-y-soluciones)

---

## 1. Interfaces y asignación

Ruta en pfSense: `Interfaces > Assignments`

| Interfaz pfSense | Puerto físico | Descripción | IP asignada |
|-----------------|---------------|-------------|-------------|
| WAN | em0 | Salida a Internet (DHCP desde nodo Cloud GNS3) | Dinámica (DHCP) |
| LAN | em1 | Trunk hacia switch IOU / Gateway VLAN 20 | 192.168.20.1/24 |
| IOT | em1.10 | Subinterfaz VLAN 10 sobre em1 | 192.168.10.1/24 |
| ADMIN | em1.30 | Subinterfaz VLAN 30 sobre em1 | 192.168.30.1/24 |

> ℹ️ No se creó subinterfaz VLAN 20 en pfSense. La red de servidores circula por la interfaz LAN física `em1` sin etiqueta VLAN (native VLAN 20 en el trunk del switch).

### Pasos de configuración inicial

1. Acceder a la consola de texto de pfSense en GNS3
2. Asignar interfaces:
   - `em0` → WAN
   - `em1` → LAN
3. Completar el **Setup Wizard** vía web (`http://192.168.20.1`):
   - Hostname, servidor DNS
   - Confirmar parámetros de red LAN
4. Ir a `Interfaces > Assignments > VLANs` y crear las VLANs sobre `em1`

---

## 2. VLANs creadas

Ruta en pfSense: `Interfaces > Assignments > VLANs`

| VLAN Tag | Interfaz padre | Descripción | Nombre en pfSense |
|----------|---------------|-------------|-------------------|
| 10 | em1 | Zona IoT | IOT |
| 30 | em1 | Zona Administración | ADMIN |

> La VLAN 20 (Servidores) no necesita subinterfaz — usa la LAN física `em1` directamente.

Tras crear las VLANs, asignarlas como interfaces desde `Interfaces > Assignments`:
- Habilitar cada interfaz (Enable)
- Asignar IP estática correspondiente
- Guardar y aplicar cambios

---

## 3. Servidor DHCP por interfaz

Ruta en pfSense: `Services > DHCP Server`

| Interfaz | Subred | Rango DHCP desde | Rango DHCP hasta | Gateway |
|----------|--------|------------------|------------------|---------|
| LAN (VLAN 20) | 192.168.20.0/24 | 192.168.20.10 | 192.168.20.100 | 192.168.20.1 |
| IOT (VLAN 10) | 192.168.10.0/24 | 192.168.10.10 | 192.168.10.100 | 192.168.10.1 |
| ADMIN (VLAN 30) | 192.168.30.0/24 | 192.168.30.10 | 192.168.30.100 | 192.168.30.1 |

> El servidor Ubuntu obtiene la IP `192.168.20.54` por DHCP desde la interfaz LAN (VLAN 20).

---

## 4. Reglas de Firewall

Ruta en pfSense: `Firewall > Rules`

### Interfaz LAN (VLAN 20 – Servidores)

pfSense genera automáticamente una regla permisiva por defecto al crear la LAN:

| Protocolo | Origen | Destino | Acción | Descripción |
|-----------|--------|---------|--------|-------------|
| IPv4 * | LAN net | * | ✅ Pass | Default allow LAN to any rule |
| IPv6 * | LAN net | * | ✅ Pass | Default allow LAN IPv6 to any rule |

### Interfaz IOT (VLAN 10 – IoT)

Sin regla de salida a Internet — los dispositivos solo alcanzan su gateway:

| Protocolo | Origen | Destino | Puerto | Acción | Descripción |
|-----------|--------|---------|--------|--------|-------------|
| TCP | IOT net | 192.168.20.54 | 80, 443 | ✅ Pass | HTTP/HTTPS al servidor central |
| * | IOT net | * | * | ❌ Block | Bloqueo resto de tráfico |

> El bloqueo efectivo a Internet se consigue con la **ausencia de regla Pass** hacia la WAN. pfSense bloquea por defecto todo lo que no tiene una regla explícita.

### Interfaz ADMIN (VLAN 30 – Administración)

Regla creada manualmente desde `Firewall > Rules > ADMIN`:

| Protocolo | Origen | Destino | Acción | Descripción |
|-----------|--------|---------|--------|-------------|
| IPv4 * | ADMIN net | * | ✅ Pass | Acceso total desde red de administración |

### Interfaz WAN

Configuración por defecto de pfSense: **todo el tráfico entrante bloqueado**.

> ⚠️ **Incidente de seguridad detectado:** durante el desarrollo se utilizó el procedimiento de emergencia `pfSsh.php enableallowallwan`, que generó automáticamente una regla que permitía todo el tráfico entrante desde la WAN. Tras recuperar el acceso normal, la regla fue identificada y **eliminada de inmediato** desde `Firewall > Rules > WAN`.

---

## 5. Configuración NAT (Modo Híbrido)

Ruta en pfSense: `Firewall > NAT > Outbound`

### Problema detectado

El modo **NAT automático** de pfSense no generaba la regla de traducción necesaria para la red `192.168.30.0/24` (VLAN 30 – Admin), por lo que los equipos de administración no tenían salida a Internet.

### Solución aplicada

Cambiar el modo NAT a **Híbrido** (Hybrid Outbound NAT) y añadir manualmente la regla:

| Campo | Valor |
|-------|-------|
| Interface | WAN |
| Source | 192.168.30.0/24 |
| Destination | * (any) |
| Translation – Address | Interface Address |
| Descripción | NAT manual VLAN 30 ADMIN |

> El modo híbrido mantiene las reglas automáticas existentes y permite añadir reglas manuales adicionales sin conflicto.

---

## 6. Acceso a la interfaz web

| Acceso | URL | Credenciales por defecto |
|--------|-----|--------------------------|
| Web GUI pfSense | http://192.168.20.1 | admin / pfsense |
| Web GUI pfSense (desde ADMIN) | http://192.168.30.1 | admin / pfsense |

> 🔒 Cambiar la contraseña por defecto desde `System > User Manager` tras la instalación.

---

## 7. Errores y soluciones

| # | Error | Causa | Solución |
|---|-------|-------|----------|
| 1 | VLAN 30 sin salida a Internet | NAT automático no cubre la red `192.168.30.0/24` | Cambiar a NAT híbrido y añadir regla manual |
| 2 | Regla WAN abierta (tráfico entrante permitido) | Uso del procedimiento de emergencia `enableallowallwan` | Eliminar la regla desde `Firewall > Rules > WAN` inmediatamente tras recuperar el acceso |
| 3 | GUI inaccesible tras error de configuración | Bloqueo accidental de reglas | Acceso de emergencia por consola SSH de GNS3 |
