#!/usr/bin/env python3
"""OLED Dashboard — Reloj y Clima en pantalla SSD1306 128x64."""

import math
import time
from datetime import datetime

import pytz
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw, ImageFont

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# --- Configuración ---
TIMEZONE = pytz.timezone("America/Argentina/Buenos_Aires")
WEATHER_CITY = "Lisandro+Olmos,La+Plata,Argentina"
WEATHER_INTERVAL = 600  # 10 minutos entre consultas
SCREEN_DURATION = 5
SCROLL_SPEED = 2  # pixeles por frame de scroll

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

_weather_cache = {"data": None, "timestamp": 0}

WEATHER_EN_ES = {
    "Clear": "Despejado",
    "Sunny": "Soleado",
    "Partly cloudy": "Parcial nublado",
    "Partly Cloudy": "Parcial nublado",
    "Cloudy": "Nublado",
    "Overcast": "Cubierto",
    "Mist": "Neblina",
    "Fog": "Niebla",
    "Light rain": "Lluvia leve",
    "Moderate rain": "Lluvia moderada",
    "Heavy rain": "Lluvia fuerte",
    "Light drizzle": "Llovizna",
    "Patchy rain possible": "Posible lluvia",
    "Patchy rain nearby": "Lluvia cercana",
    "Light rain shower": "Chubasco leve",
    "Thunderstorm": "Tormenta",
    "Snow": "Nieve",
    "Haze": "Bruma",
}

DIAS = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"]
MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


def load_fonts():
    try:
        return {
            "big": ImageFont.truetype(FONT_BOLD_PATH, 36),
            "split": ImageFont.truetype(FONT_BOLD_PATH, 22),
            "desc_big": ImageFont.truetype(FONT_BOLD_PATH, 22),
            "desc_small": ImageFont.truetype(FONT_BOLD_PATH, 16),
            "date": ImageFont.truetype(FONT_BOLD_PATH, 18),
            "label": ImageFont.truetype(FONT_PATH, 12),
        }
    except (IOError, OSError):
        default = ImageFont.load_default()
        return {k: default for k in ["big", "split", "desc_big", "desc_small", "date", "label"]}


def get_weather():
    now = time.time()
    if _weather_cache["data"] and (now - _weather_cache["timestamp"]) < WEATHER_INTERVAL:
        return _weather_cache["data"]

    if not HAS_REQUESTS:
        return None

    try:
        url = f"https://wttr.in/{WEATHER_CITY}?format=j1"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        current = data["current_condition"][0]
        desc_en = current["weatherDesc"][0]["value"]
        desc_es = current.get("lang_es", [{}])
        if desc_es and desc_es[0].get("value"):
            desc = desc_es[0]["value"]
        else:
            desc = WEATHER_EN_ES.get(desc_en, desc_en)

        weather = {
            "temp": current["temp_C"],
            "humidity": current["humidity"],
            "desc": desc,
            "desc_en": desc_en,
        }
        _weather_cache["data"] = weather
        _weather_cache["timestamp"] = now
        return weather
    except Exception:
        return _weather_cache["data"]


def center_text(draw, y, text, font, width):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    x = (width - w) // 2
    draw.text((x, y), text, fill=1, font=font)


def text_width(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def word_wrap(draw, text, font, max_width):
    """Divide texto en líneas que quepan en max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if text_width(draw, test, font) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_clock(device, fonts):
    """Pantalla 1: Reloj + fecha con scroll horizontal."""
    now = datetime.now(TIMEZONE)
    hora = now.strftime("%H:%M")
    fecha = f"{DIAS[now.weekday()]} {now.day} {MESES[now.month - 1]}"

    # Medir ancho de la fecha
    tmp_img = Image.new("1", (1, 1), 0)
    tmp_draw = ImageDraw.Draw(tmp_img)
    fecha_w = text_width(tmp_draw, fecha, fonts["date"])

    gap = 40  # espacio entre repeticiones del texto
    scroll_total = fecha_w + gap
    start = time.time()

    while time.time() - start < SCREEN_DURATION:
        now = datetime.now(TIMEZONE)
        hora = now.strftime("%H:%M")

        img = Image.new("1", device.size, 0)
        draw = ImageDraw.Draw(img)

        # Hora centrada arriba
        center_text(draw, 4, hora, fonts["big"], device.width)

        # Fecha con scroll
        elapsed = time.time() - start
        offset = int(elapsed * 30) % scroll_total  # 30px por segundo
        x = device.width - offset
        draw.text((x, 48), fecha, fill=1, font=fonts["date"])
        # Segunda copia para scroll continuo
        draw.text((x + scroll_total, 48), fecha, fill=1, font=fonts["date"])

        device.display(img)
        time.sleep(0.05)


def draw_weather_data(device, fonts):
    """Pantalla 2: Temp arriba derecha, Humedad abajo izquierda."""
    weather = get_weather()

    img = Image.new("1", device.size, 0)
    draw = ImageDraw.Draw(img)

    if weather is None:
        center_text(draw, 20, "Sin datos", fonts["date"], device.width)
    else:
        font = fonts["split"]

        # Temperatura arriba a la derecha
        temp_text = f"{weather['temp']}°C"
        tw = text_width(draw, temp_text, font)
        draw.text((device.width - tw - 6, 6), temp_text, fill=1, font=font)

        # Humedad abajo a la izquierda
        hum_text = f"H {weather['humidity']}%"
        draw.text((6, 36), hum_text, fill=1, font=font)

    device.display(img)


def get_weather_icon(desc_en):
    """Mapea descripción en inglés a tipo de icono."""
    d = desc_en.lower()
    if "thunder" in d or "storm" in d:
        return "storm"
    if "snow" in d:
        return "snow"
    if "heavy rain" in d:
        return "heavy_rain"
    if "rain" in d or "drizzle" in d or "shower" in d:
        return "rain"
    if "fog" in d or "mist" in d or "haze" in d:
        return "fog"
    if "overcast" in d:
        return "overcast"
    if "partly" in d:
        return "partial"
    if "cloud" in d:
        return "cloud"
    if "clear" in d or "sunny" in d:
        return "sun"
    return "sun"


def draw_cloud(draw, cx, cy, size=1.0):
    """Dibuja una nube centrada en cx,cy."""
    s = size
    draw.ellipse([cx - 18*s, cy - 10*s, cx + 2*s, cy + 6*s], fill=1)
    draw.ellipse([cx - 8*s, cy - 16*s, cx + 12*s, cy + 2*s], fill=1)
    draw.ellipse([cx - 2*s, cy - 10*s, cx + 20*s, cy + 6*s], fill=1)
    draw.rectangle([cx - 16*s, cy - 2*s, cx + 18*s, cy + 6*s], fill=1)


def draw_icon(draw, icon_type, cx, cy):
    """Dibuja icono de clima centrado en cx, cy (area ~40x40)."""
    if icon_type == "sun":
        # Sol: circulo + rayos
        r = 10
        draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=1)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            x1 = cx + int(14 * math.cos(rad))
            y1 = cy + int(14 * math.sin(rad))
            x2 = cx + int(19 * math.cos(rad))
            y2 = cy + int(19 * math.sin(rad))
            draw.line([(x1, y1), (x2, y2)], fill=1, width=2)

    elif icon_type == "cloud":
        draw_cloud(draw, cx, cy)

    elif icon_type == "partial":
        # Sol pequeño arriba-izquierda + nube
        r = 7
        sx, sy = cx - 10, cy - 8
        draw.ellipse([sx-r, sy-r, sx+r, sy+r], fill=1)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            x1 = sx + int(10 * math.cos(rad))
            y1 = sy + int(10 * math.sin(rad))
            x2 = sx + int(14 * math.cos(rad))
            y2 = sy + int(14 * math.sin(rad))
            draw.line([(x1, y1), (x2, y2)], fill=1, width=1)
        draw_cloud(draw, cx + 6, cy + 4)

    elif icon_type == "overcast":
        # Dos nubes superpuestas
        draw_cloud(draw, cx - 4, cy - 4, 0.8)
        draw_cloud(draw, cx + 4, cy + 4)

    elif icon_type == "rain":
        draw_cloud(draw, cx, cy - 6)
        # Gotas
        for dx in [-10, 0, 10]:
            draw.line([(cx+dx, cy+10), (cx+dx-2, cy+16)], fill=1, width=1)

    elif icon_type == "heavy_rain":
        draw_cloud(draw, cx, cy - 6)
        # Más gotas
        for dx in [-12, -4, 4, 12]:
            draw.line([(cx+dx, cy+10), (cx+dx-3, cy+18)], fill=1, width=2)

    elif icon_type == "storm":
        draw_cloud(draw, cx, cy - 8)
        # Rayo
        draw.polygon([
            (cx-2, cy+4), (cx+6, cy+4),
            (cx+2, cy+12), (cx+8, cy+12),
            (cx-4, cy+22),
            (cx, cy+14), (cx-6, cy+14),
        ], fill=1)

    elif icon_type == "snow":
        draw_cloud(draw, cx, cy - 6)
        # Copos (puntos)
        for dx, dy in [(-10, 12), (0, 14), (10, 12), (-5, 18), (5, 18)]:
            draw.ellipse([cx+dx-1, cy+dy-1, cx+dx+1, cy+dy+1], fill=1)

    elif icon_type == "fog":
        # Líneas horizontales
        for i, dy in enumerate([-8, -2, 4, 10, 16]):
            w = 30 if i % 2 == 0 else 22
            draw.line([(cx - w, cy + dy), (cx + w, cy + dy)], fill=1, width=2)


def draw_weather_desc(device, fonts):
    """Pantalla 3: Icono del clima + descripción chica abajo."""
    weather = get_weather()

    img = Image.new("1", device.size, 0)
    draw = ImageDraw.Draw(img)

    if weather is None:
        center_text(draw, 24, "Sin datos", fonts["label"], device.width)
    else:
        icon_type = get_weather_icon(weather.get("desc_en", ""))
        # Icono centrado en la parte superior
        draw_icon(draw, icon_type, device.width // 2, 22)
        # Texto chico abajo
        center_text(draw, 50, weather["desc"], fonts["label"], device.width)

    device.display(img)


def main():
    serial = i2c(port=1, address=0x3C)
    device = ssd1306(serial, width=128, height=64)
    device.contrast(200)

    fonts = load_fonts()
    screens = [draw_clock, draw_weather_data, draw_weather_desc]
    current = 0

    get_weather()
    print("OLED Dashboard iniciado")

    while True:
        try:
            screen = screens[current]
            if screen == draw_clock:
                # draw_clock maneja su propia duración con scroll
                screen(device, fonts)
            else:
                screen(device, fonts)
                time.sleep(SCREEN_DURATION)
            current = (current + 1) % len(screens)
        except KeyboardInterrupt:
            device.clear()
            print("\nDashboard detenido")
            break
        except Exception as e:
            print(f"Error en pantalla {current}: {e}")
            current = (current + 1) % len(screens)
            time.sleep(SCREEN_DURATION)


if __name__ == "__main__":
    main()
