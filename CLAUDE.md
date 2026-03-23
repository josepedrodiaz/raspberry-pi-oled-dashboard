# Raspberry Pi OLED Dashboard — Claude Code Instructions

## Proyecto
Dashboard para pantalla OLED SSD1306 128x64 conectada a Raspberry Pi B+ via I2C.
Muestra reloj, datos meteorologicos e iconos del clima en loop continuo.

## Hardware
- **Raspberry Pi:** Modelo 2011 (B+), armv6l, single-core ARM11, 512MB RAM
- **Kernel:** Linux 6.12.47 (Raspbian Trixie)
- **Pantalla:** SSD1306 OLED 128x64, monocromatica
- **Conexion pantalla:** I2C (bus 1, direccion 0x3C)

## Archivos del proyecto
- `oled_dashboard.py` — script principal del dashboard
- `oled-dashboard.service` — unit file de systemd
- `README.md` — documentacion publica
- `TODO.md` — features pendientes

## Deployment
- **Destino:** `/home/domi/oled_dashboard.py` en la Pi
- **Servicio:** `/etc/systemd/system/oled-dashboard.service`
- **Deploy:** `scp oled_dashboard.py domi@192.168.100.164:/home/domi/`
- **Restart:** `ssh domi@192.168.100.164 'sudo systemctl restart oled-dashboard'`

## Conexion SSH
- **Hostname:** domihost
- **SSH:** `ssh domi@192.168.100.164`
- **Usuario en grupo i2c:** si (permisos OK, no necesita sudo)
- Ver memory/ssh-connection.md para credenciales

## Dependencias en la Pi
- `luma.oled` 3.15.0, `luma.core` 2.5.3, `Pillow` 12.1.1
- `pytz`, `requests` (system package)
- Fuentes: `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` y `-Bold.ttf`

## Pantallas del dashboard (3, rotan cada 5s)
1. **Reloj** — hora 36px bold (sin segundos) + fecha 18px bold con scroll horizontal
2. **Temp/Humedad** — temperatura arriba derecha 22px, humedad abajo izquierda 22px
3. **Icono clima** — icono pixel art (sol, nube, lluvia, tormenta, nieve, niebla) + descripcion 12px

## API de clima
- **wttr.in** — API gratuita, sin key
- **Ubicacion:** Lisandro Olmos, La Plata, Argentina (resuelve como Esquina Negra, Buenos Aires)
- **Cache:** 10 minutos entre consultas
- **Traduccion:** campo `lang_es` del API + diccionario local fallback

## Trampas y lecciones aprendidas
1. **El proceso debe mantenerse vivo** — luma.oled apaga la pantalla al terminar el script
2. **NO mezclar i2cset con luma.oled** — deja la pantalla en estado inconsistente
3. **Chip funciona como SSD1306 y SH1106** — usar `ssd1306` como driver principal
4. **`rotate=0`** es la orientacion correcta

## Datos tecnicos
- **Chip:** SSD1306 (compatible tambien con driver SH1106 de luma)
- **Bus:** I2C (SPI no habilitado)
- **Direccion I2C:** 0x3C
- **Resolucion:** 128x64
- **Config I2C:** `dtparam=i2c_arm=on` en `/boot/firmware/config.txt`
