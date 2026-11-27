"""
Simulador de eventos en vivo para el Workshop de Fabric IQ.

Reproduce los eventos del hangar hacia un Eventstream de Fabric usando el
endpoint personalizado (Custom endpoint / REST API), para que la ontologia
tenga una serie de tiempo real durante la sesion.

Uso:
    export EVENTSTREAM_URL="https://<tu-endpoint>.servicebus.windows.net/..."
    python3 stream_events.py --rate 8 --minutes 60

Si no defines EVENTSTREAM_URL, el script imprime los eventos por consola,
que sirve para probar sin conexion.

El modo por defecto desplaza las marcas de tiempo al momento actual, de modo
que el tablero en vivo siempre muestre actividad reciente.
"""

import argparse
import csv
import json
import os
import random
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = os.path.join(os.path.dirname(HERE), "data", "realtime", "work_order_events.csv")


def load_pool():
    with open(EVENTS, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # nos quedamos con los eventos mas recientes: son los de visitas activas
    rows.sort(key=lambda r: r["event_time"])
    return rows[-6000:]


def send(url, payload, session):
    if not url:
        print(json.dumps(payload, ensure_ascii=False))
        return True
    try:
        r = session.post(url, json=payload, timeout=10)
        if r.status_code >= 300:
            print(f"  aviso: HTTP {r.status_code} {r.text[:120]}", file=sys.stderr)
            return False
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  aviso: {e}", file=sys.stderr)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=6.0, help="eventos por segundo")
    ap.add_argument("--minutes", type=float, default=30.0, help="duracion en minutos")
    ap.add_argument("--burst", action="store_true",
                    help="inyecta una rafaga de pausas por falta de repuestos, para disparar la alerta")
    args = ap.parse_args()

    url = os.environ.get("EVENTSTREAM_URL", "")
    session = None
    if url:
        try:
            import requests  # noqa: PLC0415
            session = requests.Session()
        except ImportError:
            print("Falta requests: pip install requests", file=sys.stderr)
            sys.exit(1)
    else:
        print("EVENTSTREAM_URL no definido: modo consola.\n", file=sys.stderr)

    pool = load_pool()
    print(f"{len(pool)} eventos en el pool. Enviando a {args.rate} ev/s durante {args.minutes} min.",
          file=sys.stderr)

    deadline = time.time() + args.minutes * 60
    delay = 1.0 / args.rate if args.rate > 0 else 0
    sent = 0
    i = 0
    while time.time() < deadline:
        row = dict(pool[i % len(pool)])
        i += 1
        # la marca de tiempo es ahora: el tablero debe verse vivo
        row["event_time"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        row["event_id"] = f"EVL{int(time.time() * 1000) % 10**9:09d}{i % 1000:03d}"
        if args.burst and random.random() < 0.45:
            row["event_type"] = "WorkPaused"
            row["pause_reason_en"] = "Awaiting Parts"
            row["pause_reason_es"] = "En espera de repuestos"
            row["pause_duration_min"] = str(random.randint(180, 900))
        for k in ("pause_duration_min",):
            row[k] = int(row[k]) if str(row[k]).strip().isdigit() else None
        if send(url, row, session):
            sent += 1
        if sent % 100 == 0 and sent:
            print(f"  {sent} eventos enviados", file=sys.stderr)
        time.sleep(delay)

    print(f"Listo. {sent} eventos enviados.", file=sys.stderr)


if __name__ == "__main__":
    main()
