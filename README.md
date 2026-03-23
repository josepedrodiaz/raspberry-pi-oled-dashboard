# Raspberry Pi OLED Dashboard

Dashboard para pantalla OLED SSD1306 128x64 en Raspberry Pi. Muestra reloj, clima y temperatura en un loop continuo.

## Pantallas

El dashboard rota entre 3 pantallas cada 5 segundos:

### 1. Reloj + Fecha
- Hora en formato 24h (36px bold)
- Fecha en espanol con scroll horizontal automatico

### 2. Temperatura y Humedad
- Temperatura actual arriba a la derecha
- Humedad abajo a la izquierda

### 3. Icono del Clima
- Icono pixel art segun el estado del tiempo (sol, nubes, lluvia, tormenta, nieve, niebla)
- Descripcion en espanol debajo

## Hardware necesario

- Raspberry Pi (probado en Model B+)
- Pantalla OLED SSD1306 128x64 conectada por I2C
- Conexion a internet (para datos del clima)

## Instalacion

### 1. Dependencias del sistema

```bash
sudo apt-get install python3-dev python3-pip python3-pil libjpeg-dev zlib1g-dev libfreetype6-dev
```

### 2. Dependencias Python

```bash
pip3 install luma.oled pytz requests --break-system-packages
```

### 3. Copiar el script

```bash
cp oled_dashboard.py /home/$USER/oled_dashboard.py
```

### 4. Probar manualmente

```bash
python3 /home/$USER/oled_dashboard.py
```

### 5. Instalar como servicio

Editar `oled-dashboard.service` y cambiar `User=domi` por tu usuario. Luego:

```bash
sudo cp oled-dashboard.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable oled-dashboard
sudo systemctl start oled-dashboard
```

## Configuracion

Editar las constantes al inicio de `oled_dashboard.py`:

| Variable | Descripcion | Default |
|---|---|---|
| `TIMEZONE` | Zona horaria | `America/Argentina/Buenos_Aires` |
| `WEATHER_CITY` | Ubicacion para wttr.in | `Lisandro+Olmos,La+Plata,Argentina` |
| `WEATHER_INTERVAL` | Segundos entre consultas al clima | `600` (10 min) |
| `SCREEN_DURATION` | Segundos por pantalla | `5` |

## API de clima

Usa [wttr.in](https://wttr.in) — API gratuita, sin API key necesaria.

- Los datos se cachean 10 minutos para no saturar la API
- Las descripciones se traducen a espanol automaticamente
- Si falla la conexion, muestra "Sin datos"

## Comandos utiles

```bash
# Ver estado del servicio
sudo systemctl status oled-dashboard

# Ver logs en tiempo real
journalctl -u oled-dashboard -f

# Reiniciar despues de cambios
sudo systemctl restart oled-dashboard

# Parar el dashboard
sudo systemctl stop oled-dashboard
```

## Conexion I2C

```bash
# Verificar que la pantalla esta conectada
sudo i2cdetect -y 1
# Debe mostrar "3c" en la fila 30
```

## Licencia

MIT
