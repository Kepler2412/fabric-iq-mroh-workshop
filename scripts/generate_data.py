"""
Generador del dataset sintetico para el Workshop de Fabric IQ.

Dominio: MRO aeronautico (mantenimiento, reparacion y overhaul de fuselaje).
Grupo ficticio "AeroNova MRO Group" con 4 OpCos.

IMPORTANTE: todos los datos son sinteticos. No provienen de ningun cliente real.
El vocabulario es bilingue (es/en) a proposito, para ejercitar agentes que deben
responder en el idioma del usuario.

Salida: CSV en data/batch/ y data/realtime/
"""

import csv
import os
import random
from datetime import datetime, timedelta

random.seed(20261127)

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
BATCH = os.path.join(ROOT, "batch")
REALTIME = os.path.join(ROOT, "realtime")
for d in (BATCH, REALTIME):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- referencia

OPCOS = [
    # code, name, city, country, timezone, bays, opened
    ("ANV-SAL", "AeroNova El Salvador", "San Salvador", "SV", "America/El_Salvador", 18, 1998),
    ("ANV-JAX", "AeroNova Jacksonville", "Jacksonville", "US", "America/New_York", 6, 2006),
    ("ANV-QRO", "AeroNova Queretaro", "Queretaro", "MX", "America/Mexico_City", 5, 2012),
    ("ANV-RNG", "AeroNova Rionegro", "Rionegro", "CO", "America/Bogota", 4, 2021),
]

AC_TYPES = [
    ("A320-200", "Airbus", "Narrowbody"),
    ("A321-200", "Airbus", "Narrowbody"),
    ("A320neo", "Airbus", "Narrowbody"),
    ("B737-800", "Boeing", "Narrowbody"),
    ("B737-900ER", "Boeing", "Narrowbody"),
    ("B757-200", "Boeing", "Narrowbody"),
    ("E190", "Embraer", "Regional"),
    ("A330-200", "Airbus", "Widebody"),
]

OPERATORS = [
    "AirLatam", "Caribe Express", "NorthStar Airways", "Pacifico Air",
    "TransAndes Cargo", "Golfo Airlines", "Altiplano Air", "Mar Azul Airways",
]

# ATA 100 - capitulos usados en mantenimiento de fuselaje, con nombre bilingue
ATA = [
    ("05", "Time Limits / Maintenance Checks", "Limites de tiempo / Revisiones"),
    ("21", "Air Conditioning", "Aire acondicionado"),
    ("24", "Electrical Power", "Energia electrica"),
    ("25", "Equipment / Furnishings", "Equipamiento / Interiores"),
    ("27", "Flight Controls", "Controles de vuelo"),
    ("28", "Fuel", "Combustible"),
    ("29", "Hydraulic Power", "Sistema hidraulico"),
    ("32", "Landing Gear", "Tren de aterrizaje"),
    ("33", "Lights", "Luces"),
    ("38", "Water / Waste", "Agua / Residuos"),
    ("51", "Standard Practices / Structures", "Practicas estandar / Estructuras"),
    ("52", "Doors", "Puertas"),
    ("53", "Fuselage", "Fuselaje"),
    ("54", "Nacelles / Pylons", "Gondolas / Pilones"),
    ("55", "Stabilizers", "Estabilizadores"),
    ("56", "Windows", "Ventanas"),
    ("57", "Wings", "Alas"),
    ("71", "Power Plant", "Planta motriz"),
]
ATA_STRUCT = ["51", "52", "53", "54", "55", "56", "57"]  # capitulos estructurales

CHECK_TYPES = [
    ("C-Check", 14, 26),
    ("D-Check", 35, 60),
    ("HMV", 20, 40),
    ("Cabin Modification", 8, 18),
    ("Paint", 7, 12),
    ("Cargo Conversion", 45, 75),
]

VISIT_STATUS = ["Completed", "Completed", "Completed", "Completed", "In Progress", "Planned"]

FINDING_TYPES = [
    ("Corrosion", "Corrosion"),
    ("Crack", "Fisura"),
    ("Dent", "Abolladura"),
    ("Delamination", "Delaminacion"),
    ("Wear", "Desgaste"),
    ("Lightning Strike", "Impacto de rayo"),
    ("Erosion", "Erosion"),
]

CORROSION_LEVELS = ["Level 1", "Level 2", "Level 3"]

DISPOSITIONS = [
    ("Repair per SRM", "Reparacion segun SRM"),
    ("Blend-out", "Rebaje y pulido"),
    ("Doubler Installation", "Instalacion de refuerzo"),
    ("Component Replacement", "Reemplazo de componente"),
    ("Defer with Limits", "Diferido con limites"),
    ("Return to Service", "Retorno a servicio"),
]

WING_LOCATIONS = [
    "Wing lower skin, LH, between stringers {a} and {b}",
    "Wing lower skin, RH, between stringers {a} and {b}",
    "Wing front spar, LH, rib {a} area",
    "Wing rear spar, RH, rib {a} area",
    "Wing upper skin, LH, outboard of rib {a}",
    "Wing-to-body fairing, LH, station {s}",
    "Wing leading edge, RH, slat track {a} area",
    "Wing trailing edge, LH, flap track {a} attachment",
    "Center wing box, lower panel, station {s}",
    "Wing fuel tank, LH, bay {a} lower surface",
]

GENERIC_LOCATIONS = [
    "Fuselage lower lobe, station {s}, LH",
    "Cargo compartment floor, station {s}",
    "Main landing gear bay, RH sidewall",
    "Pressure bulkhead, station {s}",
    "Passenger door 2L surround structure",
    "Horizontal stabilizer, LH, rib {a}",
    "Vertical stabilizer attachment fitting",
    "Nacelle inlet lip, engine {a}",
]

WO_TEMPLATES_ES = [
    "Inspeccion visual general de {area}",
    "Inspeccion detallada de {area}",
    "Remocion e instalacion de paneles de acceso en {area}",
    "Prueba funcional del sistema de {area}",
    "Limpieza y tratamiento anticorrosivo en {area}",
    "Verificacion de torque en herrajes de {area}",
    "Reemplazo de sellos en {area}",
    "Inspeccion no destructiva por corrientes parasitas en {area}",
]

WO_TEMPLATES_EN = [
    "General visual inspection of {area}",
    "Detailed inspection of {area}",
    "Removal and installation of access panels in {area}",
    "Functional test of {area} system",
    "Cleaning and corrosion prevention treatment in {area}",
    "Torque check on {area} fittings",
    "Seal replacement in {area}",
    "Eddy current NDT inspection of {area}",
]

NR_TEMPLATES_ES = [
    "Hallazgo no rutinario: {finding} detectada en {area}",
    "Discrepancia reportada: {finding} en {area}, requiere evaluacion de ingenieria",
    "{finding} fuera de limites en {area}, se solicita EA",
]

NR_TEMPLATES_EN = [
    "Non-routine finding: {finding} detected at {area}",
    "Reported discrepancy: {finding} at {area}, engineering evaluation required",
    "{finding} beyond limits at {area}, EA requested",
]

PART_FAMILIES = [
    ("FASTENER", "Remaches y tornilleria", 2, 40),
    ("SEALANT", "Sellantes y adhesivos", 15, 120),
    ("SKIN-PANEL", "Paneles de revestimiento", 800, 9000),
    ("BRACKET", "Herrajes y soportes", 90, 1400),
    ("SEAL", "Sellos y empaques", 25, 300),
    ("FILTER", "Filtros", 40, 450),
    ("HOSE", "Mangueras", 70, 900),
    ("LIGHT-ASSY", "Conjuntos de iluminacion", 120, 1600),
]

EVENT_TYPES = [
    "TaskCardScanned", "WorkStarted", "WorkPaused", "WorkResumed",
    "NonRoutineRaised", "PartRequested", "PartReceived",
    "InspectionPassed", "InspectionFailed", "WorkCompleted",
]

PAUSE_REASONS = [
    ("AWP", "Awaiting Parts", "En espera de repuestos"),
    ("AWE", "Awaiting Engineering", "En espera de ingenieria"),
    ("AWI", "Awaiting Inspection", "En espera de inspeccion"),
    ("SHIFT", "Shift Change", "Cambio de turno"),
    ("TOOL", "Awaiting Tooling", "En espera de herramienta"),
    ("ACCESS", "Access Restricted", "Acceso restringido"),
]

START = datetime(2024, 1, 8)
END = datetime(2026, 11, 20)


def w(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
    print(f"{os.path.basename(path):34s} {len(rows):>8,} filas")


# ---------------------------------------------------------------- 1. opco

opco_rows = []
for code, name, city, country, tz, bays, opened in OPCOS:
    opco_rows.append([code, name, city, country, tz, bays, opened,
                      "EASA Part-145, FAA Part-145" if country != "SV" else "FAA Part-145, EASA Part-145, DGAC"])
w(os.path.join(BATCH, "opco.csv"),
  ["opco_code", "opco_name", "city", "country_code", "timezone", "bay_count", "opened_year", "certifications"],
  opco_rows)

# ---------------------------------------------------------------- 1b. date

MESES_ES = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
MESES_EN = ["", "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"]

date_rows = []
d = datetime(2024, 1, 1)
while d <= datetime(2026, 12, 31):
    date_rows.append([
        d.strftime("%Y-%m-%d"), d.year, (d.month - 1) // 3 + 1, f"Q{(d.month - 1) // 3 + 1} {d.year}",
        d.month, MESES_ES[d.month], MESES_EN[d.month], d.strftime("%Y-%m"),
        d.day, int(d.strftime("%V")), 1 if d.weekday() >= 5 else 0,
    ])
    d += timedelta(days=1)
w(os.path.join(BATCH, "date.csv"),
  ["date_key", "year", "quarter", "quarter_label", "month_number", "month_name_es",
   "month_name_en", "year_month", "day_of_month", "iso_week", "is_weekend"],
  date_rows)

# ---------------------------------------------------------------- 2. aircraft

aircraft_rows = []
for i in range(1, 121):
    t, mfr, cat = random.choice(AC_TYPES)
    op = random.choice(OPERATORS)
    reg = f"{random.choice(['N', 'XA-', 'HK-', 'YS-', 'PR-'])}{random.randint(100, 999)}{random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}"
    year = random.randint(2004, 2022)
    aircraft_rows.append([
        f"AC{i:04d}", reg, t, mfr, cat, op, year,
        random.randint(8000, 72000),   # total flight hours
        random.randint(4000, 38000),   # total cycles
    ])
w(os.path.join(BATCH, "aircraft.csv"),
  ["aircraft_id", "registration", "aircraft_type", "manufacturer", "category",
   "operator_name", "year_built", "total_flight_hours", "total_cycles"],
  aircraft_rows)

# ---------------------------------------------------------------- 3. visit

visit_rows = []
visits = []
vid = 0
d = START
while d < END:
    for code, _n, _c, _co, _tz, bays, _o in OPCOS:
        # llegadas proporcionales al tamano del sitio
        for _ in range(max(1, bays // 5)):
            if random.random() > 0.55:
                continue
            vid += 1
            ac = random.choice(aircraft_rows)
            check, dmin, dmax = random.choice(CHECK_TYPES)
            planned_days = random.randint(dmin, dmax)
            start = d + timedelta(days=random.randint(0, 6))
            planned_end = start + timedelta(days=planned_days)
            status = random.choice(VISIT_STATUS)
            if start > END - timedelta(days=20):
                status = random.choice(["In Progress", "Planned"])
            # desviacion real frente a plan
            if status == "Completed":
                slip = random.choices([0, 1, 2, 3, 5, 8, 12], weights=[28, 22, 16, 12, 10, 8, 4])[0]
                actual_end = planned_end + timedelta(days=slip)
                actual_end_s = actual_end.strftime("%Y-%m-%d")
                tat_actual = (actual_end - start).days
            else:
                slip = 0
                actual_end_s = ""
                tat_actual = ""
            bay = f"{code}-B{random.randint(1, bays):02d}"
            visit_rows.append([
                f"V{vid:06d}", code, ac[0], ac[1], ac[2], ac[5], check, bay,
                start.strftime("%Y-%m-%d"), planned_end.strftime("%Y-%m-%d"), actual_end_s,
                planned_days, tat_actual, slip if status == "Completed" else "", status,
            ])
            visits.append({
                "id": f"V{vid:06d}", "opco": code, "ac": ac[0], "ac_type": ac[2],
                "start": start, "planned_end": planned_end, "status": status,
                "check": check, "bay": bay, "days": planned_days,
            })
    d += timedelta(days=7)

w(os.path.join(BATCH, "visit.csv"),
  ["visit_id", "opco_code", "aircraft_id", "registration", "aircraft_type", "operator_name",
   "check_type", "bay_id", "start_date", "planned_end_date", "actual_end_date",
   "planned_tat_days", "actual_tat_days", "tat_variance_days", "visit_status"],
  visit_rows)

# ---------------------------------------------------------------- 4. work order

wo_rows = []
work_orders = []
won = 0
for v in visits:
    n = max(8, int(v["days"] * random.uniform(1.4, 2.6)))
    for _ in range(n):
        won += 1
        chap, en, es = random.choice(ATA)
        is_nr = random.random() < 0.22
        area_en = en
        area_es = es
        if is_nr:
            f_en, f_es = random.choice(FINDING_TYPES)
            desc_es = random.choice(NR_TEMPLATES_ES).format(finding=f_es, area=area_es)
            desc_en = random.choice(NR_TEMPLATES_EN).format(finding=f_en, area=area_en)
            planned_h = round(random.uniform(2, 40), 1)
        else:
            i = random.randrange(len(WO_TEMPLATES_ES))
            desc_es = WO_TEMPLATES_ES[i].format(area=area_es)
            desc_en = WO_TEMPLATES_EN[i].format(area=area_en)
            planned_h = round(random.uniform(0.5, 16), 1)
        if v["status"] == "Completed":
            st = random.choices(["Closed", "Closed", "Closed", "Cancelled"], weights=[70, 20, 8, 2])[0]
            actual_h = round(planned_h * random.uniform(0.7, 2.1), 1) if st == "Closed" else ""
        elif v["status"] == "In Progress":
            st = random.choice(["Closed", "Open", "In Work", "On Hold"])
            actual_h = round(planned_h * random.uniform(0.5, 1.6), 1) if st == "Closed" else ""
        else:
            st = "Open"
            actual_h = ""
        opened = v["start"] + timedelta(days=random.randint(0, max(1, v["days"] - 1)))
        wo_id = f"WO{won:07d}"
        wo_rows.append([
            wo_id, v["id"], v["opco"], chap, en, es,
            "Non-Routine" if is_nr else "Routine",
            desc_es, desc_en, planned_h, actual_h, st,
            opened.strftime("%Y-%m-%d"),
            random.choice(["Structures", "Avionics", "Interiors", "Powerplant", "Systems"]),
        ])
        work_orders.append({
            "id": wo_id, "visit": v["id"], "opco": v["opco"], "chap": chap,
            "nr": is_nr, "opened": opened, "status": st, "ac_type": v["ac_type"],
            "planned_h": planned_h,
        })

w(os.path.join(BATCH, "work_order.csv"),
  ["work_order_id", "visit_id", "opco_code", "ata_chapter", "ata_chapter_name_en",
   "ata_chapter_name_es", "wo_type", "description_es", "description_en",
   "planned_labor_hours", "actual_labor_hours", "wo_status", "opened_date", "skill_area"],
  wo_rows)

# ---------------------------------------------------------------- 5. engineering authorization

ea_rows = []
# las EA nacen de hallazgos no rutinarios estructurales
nr_struct = [o for o in work_orders if o["nr"] and o["chap"] in ATA_STRUCT]
random.shuffle(nr_struct)
sample = nr_struct[:1800]
ean = 0
for o in sample:
    ean += 1
    chap = o["chap"]
    # sesgo deliberado: ATA 57 (alas) concentra corrosion, que es el caso prioritario
    if chap == "57":
        f_en, f_es = random.choices(FINDING_TYPES, weights=[55, 12, 10, 5, 10, 3, 5])[0]
    else:
        f_en, f_es = random.choice(FINDING_TYPES)
    loc_pool = WING_LOCATIONS if chap == "57" else GENERIC_LOCATIONS
    loc = random.choice(loc_pool).format(a=random.randint(2, 28), b=random.randint(29, 46), s=random.randint(200, 1400))
    disp_en, disp_es = random.choice(DISPOSITIONS)
    level = random.choice(CORROSION_LEVELS) if f_en == "Corrosion" else ""
    rep_h = round(random.uniform(4, 180), 1)
    interval = random.choice(["", "", 180, 365, 540, 730, 1095])
    status = random.choices(["Approved", "Approved", "Approved", "Superseded", "Draft"], weights=[60, 20, 10, 7, 3])[0]
    issued = o["opened"] + timedelta(days=random.randint(1, 9))
    sum_en = (f"{f_en} found at {loc}. Disposition: {disp_en}."
              f"{' Corrosion ' + level + ' per SRM 51-10.' if level else ''}"
              f" Estimated repair effort {rep_h} MH.")
    sum_es = (f"Se detecta {f_es.lower()} en {loc}. Disposicion: {disp_es}."
              f"{' Corrosion ' + level + ' segun SRM 51-10.' if level else ''}"
              f" Esfuerzo estimado de reparacion {rep_h} HH.")
    ea_rows.append([
        f"EA-{issued.year}-{ean:05d}", o["id"], o["visit"], o["opco"], o["ac_type"],
        chap, f_en, f_es, level, loc, disp_en, disp_es, rep_h, interval, status,
        issued.strftime("%Y-%m-%d"), sum_en, sum_es,
        f"https://sharepoint.local/ea/EA-{issued.year}-{ean:05d}.pdf",
    ])

ea_rows.sort(key=lambda r: r[15])
w(os.path.join(BATCH, "engineering_authorization.csv"),
  ["ea_number", "work_order_id", "visit_id", "opco_code", "aircraft_type", "ata_chapter",
   "finding_type_en", "finding_type_es", "corrosion_level", "location_description",
   "disposition_en", "disposition_es", "estimated_repair_hours", "reinspection_interval_days",
   "ea_status", "issue_date", "summary_en", "summary_es", "document_url"],
  ea_rows)

# ---------------------------------------------------------------- 6. part consumption

part_rows = []
pn = 0
for o in random.sample(work_orders, k=min(26000, len(work_orders))):
    for _ in range(random.randint(1, 3)):
        pn += 1
        fam, fam_es, lo, hi = random.choice(PART_FAMILIES)
        qty = random.randint(1, 60) if fam == "FASTENER" else random.randint(1, 6)
        unit = round(random.uniform(lo, hi), 2)
        part_rows.append([
            f"PC{pn:07d}", o["id"], o["visit"], o["opco"],
            f"{fam}-{random.randint(1000, 9999)}", fam, fam_es, qty, unit,
            round(qty * unit, 2),
            o["opened"].strftime("%Y-%m-%d"),
            random.choices(["In Stock", "Ordered", "AOG Order"], weights=[72, 22, 6])[0],
        ])
w(os.path.join(BATCH, "part_consumption.csv"),
  ["consumption_id", "work_order_id", "visit_id", "opco_code", "part_number",
   "part_family", "part_family_es", "quantity", "unit_cost_usd", "total_cost_usd",
   "consumption_date", "sourcing_status"],
  part_rows)

# ---------------------------------------------------------------- 7. eventos (tiempo real)

ev_rows = []
evn = 0
# eventos solo de las visitas recientes: es el flujo "en vivo" del hangar
recent = [v for v in visits if v["start"] > END - timedelta(days=270)]
recent_wo = [o for o in work_orders if o["visit"] in {v["id"] for v in recent}]
for o in recent_wo:
    v = next(x for x in recent if x["id"] == o["visit"])
    t = datetime.combine(o["opened"].date(), datetime.min.time()) + timedelta(
        hours=random.randint(6, 18), minutes=random.randint(0, 59))
    tech = f"TEC{random.randint(1, 420):04d}"
    seq = ["TaskCardScanned", "WorkStarted"]
    if random.random() < 0.38:
        seq += ["WorkPaused", "WorkResumed"]
    if o["nr"]:
        seq.insert(2, "NonRoutineRaised")
        if random.random() < 0.6:
            seq += ["PartRequested", "PartReceived"]
    if o["status"] == "Closed":
        seq += ["InspectionFailed", "WorkResumed"] if random.random() < 0.12 else []
        seq += ["InspectionPassed", "WorkCompleted"]
    for et in seq:
        evn += 1
        t += timedelta(minutes=random.randint(12, 420))
        reason = ""
        reason_es = ""
        dur = ""
        if et == "WorkPaused":
            rc, ren, res = random.choice(PAUSE_REASONS)
            reason, reason_es = ren, res
            dur = random.randint(20, 960)
        ev_rows.append([
            f"EV{evn:08d}", t.strftime("%Y-%m-%dT%H:%M:%SZ"), et, o["id"], o["visit"],
            o["opco"], v["bay"], tech, o["chap"],
            "Non-Routine" if o["nr"] else "Routine", reason, reason_es, dur,
        ])

ev_rows.sort(key=lambda r: r[1])
w(os.path.join(REALTIME, "work_order_events.csv"),
  ["event_id", "event_time", "event_type", "work_order_id", "visit_id", "opco_code",
   "bay_id", "technician_id", "ata_chapter", "wo_type", "pause_reason_en",
   "pause_reason_es", "pause_duration_min"],
  ev_rows)

# ---------------------------------------------------------------- resumen

print("\nResumen")
print(f"  OpCos                      {len(opco_rows):>8,}")
print(f"  Aeronaves                  {len(aircraft_rows):>8,}")
print(f"  Visitas                    {len(visit_rows):>8,}")
print(f"  Ordenes de trabajo         {len(wo_rows):>8,}")
print(f"  Engineering Authorizations {len(ea_rows):>8,}")
print(f"  Consumo de partes          {len(part_rows):>8,}")
print(f"  Eventos (tiempo real)      {len(ev_rows):>8,}")
ea57 = sum(1 for r in ea_rows if r[5] == "57" and r[6] == "Corrosion")
print(f"  EA de corrosion en ala     {ea57:>8,}")
