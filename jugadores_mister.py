#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TODOS LOS JUGADORES DE LA LIGA (puntos, media, últimas 5 jornadas, valor, estado, próximo rival)

Pide a Mister la lista completa del buscador de jugadores (50 por página) y guarda:
  - jugadores.json            foto del día de cada jugador (valor, valor de ayer, forma, estado, próximo partido, dueño)
  - jugadores_historial.json  memoria acumulada: puntos de cada jugador en cada jornada y valor de cada día

La lista da las últimas 5 jornadas de cada jugador; como el script se ejecuta cada día, el historial va
creciendo y es la base de datos con la que el modelo aprende de los 500 jugadores y no solo de los que
vosotros alineáis. Usa las mismas credenciales que mister_extractor.py.

Puntos por jornada (arreglo del 28/11): la racha de 5 de Mister NO va siempre alineada con las jornadas (a unos
jugadores les falta la última, a otros les sobra la que se está jugando), así que ya no se coloca a ciegas. Por orden:
  1. los onces de la liga (mister_fantasy_data.json), que traen los puntos de cada jornada: mandan siempre;
  2. el total de la temporada de cada jugador guardado después de cada partido de su equipo ("totales"): los puntos de
     un partido son la diferencia entre dos totales seguidos (y si no sumó partido, no jugó);
  3. la racha de 5 NO se coloca por jornadas: son los últimos 5 partidos en los que estuvo CONVOCADO (un lesionado deja
     de sumar), no las últimas 5 jornadas. Se guarda con el total del día en "totales" (cómo llegaba a cada momento).
  --reconstruir rehace todo con las fotos diarias de jugadores.json guardadas en git (desde el 25/10).
Uso:  python jugadores_mister.py                 (pide la lista a Mister)
      python jugadores_mister.py respuesta.json  (prueba con una respuesta guardada, sin conectarse)
      python jugadores_mister.py --reparar       (arregla el historial ya guardado con los onces, sin conectarse)
      python jugadores_mister.py --reconstruir   (lo rehace con todas las fotos diarias de git; necesita el historial completo)
"""

import json
import os
import sys
import time
from datetime import datetime, timezone

CARPETA = os.path.dirname(os.path.abspath(__file__))
F_JUG = os.path.join(CARPETA, "jugadores.json")
F_HIST = os.path.join(CARPETA, "jugadores_historial.json")
F_CAL = os.path.join(CARPETA, "calendario.json")
F_MISTER = os.path.join(CARPETA, "mister_fantasy_data.json")
F_CACHE = os.path.join(CARPETA, "cache_mister.json")
URL = "https://mister.mundodeportivo.com/ajax/sw/players"
POSICIONES = {1: "PT", 2: "DF", 3: "MC", 4: "DL"}
POR_PAGINA = 50
MAX_PAGINAS = 40
DIAS_VALOR = 45


def filtros(ancho):
    return {
        "post": "players", "filters[position]": 0, "filters[value_from]": 0,
        "filters[value_to]": 500000000 if ancho else 24800000,
        "filters[clause_from]": 0, "filters[clause_to]": 1000000000 if ancho else 52500000,
        "filters[team]": 0, "filters[injured]": 0, "filters[favs]": 0, "filters[owner]": 0,
        "filters[benched]": 0, "filters[stealable]": 0, "order": 1, "name": "", "parentElement": "#fg-content",
    }


def limpiar(p):
    """Un jugador de la respuesta -> diccionario compacto."""
    mi = p.get("match_info") or {}
    return {
        "id": str(p["id"]),
        "name": p.get("name"),
        "pos": POSICIONES.get(p.get("position"), "?"),
        "teamId": p.get("id_team"),
        "points": p.get("points"),
        "avg": p.get("avg"),
        "status": p.get("status"),
        "streak": p.get("streak") or [],
        "value": p.get("value"),
        "prev": p.get("prev_value"),
        "clause": p.get("clause"),
        "owner": str(p["id_uc"]) if p.get("id_uc") else None,
        "ownerName": p.get("uc_name"),
        "onMarket": bool(p.get("id_market")),
        "nextHome": mi.get("is_home"),
        "nextRival": mi.get("rival_team_id"),
    }


def pedir_todo():
    import requests
    import mister_extractor as m
    ses = requests.Session()
    cab = {k: v for k, v in m.HEADERS.items() if k != "partial-request"}
    cab["content-type"] = "application/x-www-form-urlencoded; charset=UTF-8"
    cab["referer"] = m.URL_BASE + "/search"
    for ancho in (True, False):
        todos, vistos = [], set()
        for pagina in range(MAX_PAGINAS):
            datos = filtros(ancho)
            datos["offset"] = pagina * POR_PAGINA
            try:
                r = ses.post(URL, data=datos, headers=cab, timeout=30)
                j = r.json()
            except Exception as e:
                print(f"   [!] Error en la página {pagina + 1}: {e}")
                break
            if r.status_code != 200 or j.get("status") != "ok":
                print(f"   [!] Respuesta no válida en la página {pagina + 1} (HTTP {r.status_code}).")
                break
            lote = (j.get("data") or {}).get("players") or []
            nuevos = [p for p in lote if str(p["id"]) not in vistos]
            for p in nuevos:
                vistos.add(str(p["id"]))
            todos += nuevos
            print(f"   página {pagina + 1}: {len(lote)} jugadores ({len(todos)} en total)")
            if len(lote) < POR_PAGINA or not nuevos:
                break
            time.sleep(0.4)
        if len(todos) >= 100:
            return todos
        print("   Pocos jugadores con los filtros amplios: se prueban los filtros originales.")
    return todos


def ultima_jornada_cerrada():
    try:
        with open(F_CAL, encoding="utf-8") as f:
            c = json.load(f)
        fin = [g["gw"] for g in c.get("gameweeks", []) if g.get("status") == "finished"]
        return max(fin) if fin else None
    except (OSError, ValueError):
        return None


def puntos_onces(hasta):
    """Puntos de cada jugador en cada jornada cerrada según Mister, jornada a jornada: {id: {"j": puntos o None (no jugó)}}.
    Salen de los onces de la liga y de la caché del extractor (también el relleno de las primeras jornadas, q:)."""
    d = cargar(F_MISTER, {}) or {}
    out = {}
    # caché: p:<gw>:<jugador> (alineados) y q:<gw>:<jugador> (relleno de las primeras jornadas, 28/11)
    gw_de = {}
    for g in (cargar(F_CAL, {}) or {}).get("games") or []:
        if g.get("gwId") is not None:
            gw_de[str(g["gwId"])] = g.get("gw")
    for k, v in (cargar(F_CACHE, {}) or {}).items():
        partes = k.split(":")
        if len(partes) != 3 or partes[0] not in ("p", "q") or not isinstance(v, dict) or v.get("sin"):
            continue
        j = gw_de.get(partes[1])
        if j is None or (hasta is not None and j > hasta):
            continue
        bp, mins = v.get("basePoints"), v.get("minutes") or 0
        out.setdefault(partes[2], {})[str(j)] = bp if (mins > 0 or bp) and isinstance(bp, (int, float)) else None
    for jn, ms in (d.get("matchdays") or {}).items():
        try:
            j = int(str(jn).lstrip("J"))
        except ValueError:
            continue
        if hasta is None or j > hasta:
            continue
        for x in (ms or {}).values():
            for q in (x or {}).get("players") or []:
                pid, v = str(q.get("id")), q.get("basePoints", q.get("points"))
                if q.get("played") and isinstance(v, (int, float)):
                    out.setdefault(pid, {})[str(j)] = v
                elif not q.get("played"):
                    out.setdefault(pid, {}).setdefault(str(j), None)
    return out


def desplazamiento(streak, gw, anclas, jugadas=None):
    """A qué jornada va cada valor de la racha: el desplazamiento (de -3 a +1 sobre la última jornada cerrada) con el
    que TODOS los puntos ya conocidos de ese jugador coinciden, si solo hay uno. Si no se puede comprobar: None."""
    # posibles: los desplazamientos que no contradicen ningún dato conocido (también los que no se pueden comprobar).
    # Solo vale si queda uno y además coincide con algún dato (arreglo del 28/11: antes un desplazamiento sin datos
    # con los que compararse no contaba como posible, y el único comprobable parecía seguro sin serlo)
    buenos, comprobado = [], {}
    for d in (-3, -2, -1, 0, 1):
        if jugadas is not None and (gw + d) not in jugadas:
            continue  # la racha no puede acabar en una jornada que su equipo aún no ha jugado
        tot = ok = 0
        for i, v in enumerate(streak):
            g = str(gw - (len(streak) - 1 - i) + d)
            if g in anclas:
                vv = v if isinstance(v, (int, float)) else None
                tot += 1
                ok += anclas[g] == vv
        if ok == tot:
            buenos.append(d)
            comprobado[d] = tot > 0
    return buenos[0] if len(buenos) == 1 and comprobado[buenos[0]] else None


def estado_equipos():
    """Por equipo: partidos ya jugados (en orden), y si ahora mismo está jugando uno."""
    c = cargar(F_CAL, {}) or {}
    jug, ahora, ya = {}, set(), time.time() - 2 * 3600 - 15 * 60
    for g in c.get("games") or []:
        # algunos partidos se quedan como «playing» en el calendario días después: si empezó hace más de 3 h, ya se jugó
        viejo = g.get("status") == "playing" and (g.get("ts") or 0) < ya
        for t in (g.get("home"), g.get("away")):
            if g.get("status") == "played" or viejo:
                jug.setdefault(t, []).append((g.get("ts") or 0, g.get("gw")))
            elif g.get("status") == "playing":
                ahora.add(t)
    return {t: sorted(v) for t, v in jug.items()}, ahora


def actualizar_puntos(h, jugadores, gw):
    """Rellena h["puntos"] con las tres fuentes de arriba y guarda los totales de hoy. Devuelve cuántos datos cambian."""
    puntos, totales = h.setdefault("puntos", {}), h.setdefault("totales", {})
    anclas = puntos_onces(gw)
    jugados, jugando = estado_equipos()
    cambios, seguros = 0, {}

    def pon(pid, g, v):
        nonlocal cambios
        pj = puntos.setdefault(pid, {})
        if g not in pj or pj[g] != v:
            cambios += 1
        pj[g] = v

    for j in jugadores:
        pid, tot, avg = j["id"], j.get("points"), j.get("avg")
        # 2. totales: solo si su equipo no está jugando ahora (si no, el total lleva medio partido)
        pe = jugados.get(j.get("teamId")) or []
        if isinstance(tot, (int, float)) and pe and j.get("teamId") not in jugando:
            part = round(tot / avg) if avg else 0
            tj = totales.setdefault(pid, {})
            tj[str(len(pe))] = [pe[-1][1], tot, part, j.get("streak") or []]
            ant = tj.get(str(len(pe) - 1))
            # Mister a veces tarda horas en sumar el último partido: solo se apunta pasadas 20 h (si no, al día siguiente)
            reposado = time.time() - (pe[-1][0] + FIN_PARTIDO) >= 20 * 3600
            if ant and pe[-1][1] is not None and reposado and (part > ant[2] or tot == ant[1]):
                g = str(pe[-1][1])
                if g not in anclas.get(pid, {}):
                    pon(pid, g, (tot - ant[1]) if part > ant[2] else None)
                    seguros.setdefault(pid, set()).add(g)
        # 3. la racha de 5 ya NO se coloca por jornadas: son sus últimos 5 partidos CONVOCADO (un lesionado deja de
        #    sumar), así que no se sabe a qué jornada va cada valor (error de Miguel Román, 28/11). Se guarda con el total.
    # 1. los onces mandan siempre (también arreglan lo que se guardó mal antes del 28/11)
    for pid, js in anclas.items():
        for g, v in js.items():
            pon(pid, g, v)
    # jornadas con el dato de Mister jornada a jornada para casi todos (onces + relleno): la web se fía de ellas
    ids = [j["id"] for j in jugadores]
    if ids and gw:
        h["fiables"] = [n for n in range(1, gw + 1) if sum(str(n) in anclas.get(i, {}) for i in ids) >= 0.85 * len(ids)]
    return cambios


def cargar(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


FIN_PARTIDO = 2 * 3600 + 15 * 60  # un partido ha terminado 2 h 15 min después de empezar


def partidos_por_equipo():
    """{equipo: [(hora de inicio, jornada), ...]} de los partidos no aplazados del calendario."""
    c = cargar(F_CAL, {}) or {}
    out = {}
    for g in c.get("games") or []:
        if g.get("ts") and g.get("status") in ("played", "playing"):
            for t in (g.get("home"), g.get("away")):
                out.setdefault(t, []).append((g["ts"], g["gw"]))
    return {t: sorted(v) for t, v in out.items()}


def reconstruir():
    """Rehace los puntos por jornada con TODAS las fotos diarias de jugadores.json guardadas en git (arreglo del 28/11).
    - Entre dos fotos seguidas, si su equipo jugó un partido, los puntos de ese partido son la diferencia de su total
      (y si no sumó partido, no jugó). Es exacto: coincide con los onces de la liga.
    - La racha de Mister son sus últimos 5 partidos CONVOCADO (un lesionado deja de sumar partidos a la racha), así que
      la de la primera foto se coloca terminando en el partido que cuadre con los onces, y los posteriores son «no jugó».
    - Guarda en "totales" cada foto (total, partidos y racha de ese momento) para saber cómo llegaba cada jugador.
    - Los valores viejos de antes de la primera foto que no cuadren con su total de ese día se quitan.
    Solo funciona con el historial de git completo (no en los flujos, que bajan solo la última versión)."""
    import subprocess
    salida = subprocess.run(["git", "log", "--format=%H", "--", "jugadores.json"], cwd=CARPETA, capture_output=True, text=True).stdout.split()
    fotos = []
    for sha in salida:
        try:
            d = json.loads(subprocess.run(["git", "show", f"{sha}:jugadores.json"], cwd=CARPETA, capture_output=True, text=True).stdout)
            t = datetime.fromisoformat(d["updatedAt"].replace("Z", "+00:00")).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        fotos.append((t, {str(x["id"]): x for x in d.get("jugadores") or []}))
    fotos.sort(key=lambda x: x[0])
    if len(fotos) < 2:
        print("[!] Hacen falta las fotos de git (git fetch --unshallow).")
        return
    eq = partidos_por_equipo()
    anclas = puntos_onces(ultima_jornada_cerrada() or 99)
    jugados = lambda t, team, hasta: [gw for ts, gw in eq.get(team, []) if ts + FIN_PARTIDO <= hasta]

    def partidos(x):
        tot, avg = x.get("points") or 0, x.get("avg")
        return round(tot / avg) if avg else (0 if tot == 0 else None)

    # foto de cada jugador tras cada partido de su equipo: la ÚLTIMA antes del siguiente partido (Mister a veces tarda
    # horas en sumar el último partido al total, así que la primera foto de después puede ir atrasada)
    totales, cuando = {}, {}
    for t1, B in fotos:
        for pid, x in B.items():
            pj = [(ts, gw) for ts, gw in eq.get(x.get("teamId"), []) if ts + FIN_PARTIDO <= t1]
            n = partidos(x)
            if pj and n is not None:
                totales.setdefault(pid, {})[str(len(pj))] = [pj[-1][1], x.get("points") or 0, n, x.get("streak") or []]
                cuando.setdefault(pid, {})[str(len(pj))] = (t1, pj[-1][0] + FIN_PARTIDO, x.get("teamId"))
    rec = {}
    for pid, tj in totales.items():
        ks = sorted(int(k) for k in tj)
        for a, b in zip(ks, ks[1:]):
            A_, B_ = tj[str(a)], tj[str(b)]
            if cuando[pid][str(a)][2] != cuando[pid][str(b)][2]:
                continue  # cambió de equipo
            if b == ks[-1] and cuando[pid][str(b)][0] - cuando[pid][str(b)][1] < 20 * 3600:
                continue  # foto demasiado cerca del partido: puede que Mister aún no lo haya sumado
            dP, dN = B_[1] - A_[1], B_[2] - A_[2]
            if b - a == 1 and dN in (0, 1):
                rec.setdefault(pid, {})[B_[0]] = dP if dN else None
                if not dN and dP:
                    rec[pid].pop(B_[0])  # cambió el total sin sumar partido (corrección de Mister): no se sabe
            elif b - a > 1:
                gws = [gw for ts, gw in eq.get(cuando[pid][str(b)][2], []) if cuando[pid][str(a)][1] < ts + FIN_PARTIDO <= cuando[pid][str(b)][1]]
                cola = [v if isinstance(v, (int, float)) else None for v in B_[3][-len(gws):]] if gws else []
                if gws and len(cola) == len(gws) and sum(v or 0 for v in cola) == dP and sum(v is not None for v in cola) == dN:
                    for gw, v in zip(gws, cola):
                        rec.setdefault(pid, {})[gw] = v
    # la racha de la primera foto: últimos 5 partidos convocado, terminando en el que cuadre con los onces
    t0, A = fotos[0]
    dec = {}
    for pid, x in A.items():
        st, pj, an = x.get("streak") or [], jugados(None, x.get("teamId"), t0), anclas.get(pid, {})
        buenos = []
        for i in range(len(st) - 1, len(pj)):
            mapa = {str(pj[i - len(st) + 1 + k]): (v if isinstance(v, (int, float)) else None) for k, v in enumerate(st)}
            mapa.update({str(g): None for g in pj[i + 1:]})
            if not all(an[g] == v for g, v in mapa.items() if g in an):
                continue
            # y tiene que caber en su total de ese día (partidos y puntos)
            conoc = {**{g: v for g, v in an.items() if int(g) in pj}, **mapa}
            num = [v for v in conoc.values() if isinstance(v, (int, float))]
            n0 = partidos(x)
            if n0 is not None and (len(num) > n0 or (len(num) == n0 and sum(num) != (x.get("points") or 0))):
                continue
            buenos.append((mapa, any(g in an for g in mapa)))
        if len(buenos) == 1 and buenos[0][1]:
            dec[pid] = buenos[0][0]
    h = cargar(F_HIST, {"puntos": {}, "valor": {}})
    puntos = h.setdefault("puntos", {})
    cambios = quitados = 0
    for pid, js in rec.items():
        for gw, v in js.items():
            pj = puntos.setdefault(pid, {})
            if str(gw) not in anclas.get(pid, {}) and pj.get(str(gw), "x") != v:
                pj[str(gw)] = v
                cambios += 1
    for pid, mapa in dec.items():
        for g, v in mapa.items():
            pj = puntos.setdefault(pid, {})
            if g not in anclas.get(pid, {}) and pj.get(g, "x") != v:
                pj[g] = v
                cambios += 1
    # lo de antes de la primera foto que no está comprobado tiene que caber en su total de ese día
    for pid, x in A.items():
        pj, pjug = puntos.get(pid), jugados(None, x.get("teamId"), t0)
        n0 = partidos(x)
        if not pj or n0 is None:
            continue
        previos = [str(g) for g in pjug if str(g) in pj]
        num = [g for g in previos if isinstance(pj[g], (int, float))]
        if len(num) > n0 or (len(num) == n0 and sum(pj[g] for g in num) != (x.get("points") or 0)):
            for g in previos:
                if g not in anclas.get(pid, {}) and g not in dec.get(pid, {}):
                    del pj[g]
                    quitados += 1
    # y lo mismo con su total de hoy (última foto): si no cuadra, fuera lo que no está comprobado
    tU, U = fotos[-1]
    for pid, x in U.items():
        pj, pjug, nU = puntos.get(pid), jugados(None, x.get("teamId"), tU), partidos(x)
        if not pj or nU is None:
            continue
        for g in [g for g in list(pj) if g.isdigit() and int(g) <= max(pjug or [0]) and int(g) not in pjug and g not in anclas.get(pid, {})]:
            del pj[g]  # jornada en la que su equipo no jugó (aplazado): no puede tener puntos
            quitados += 1
        todos = [str(g) for g in pjug if str(g) in pj and isinstance(pj[str(g)], (int, float))]
        if len(todos) > nU or (len(todos) == nU and sum(pj[g] for g in todos) != (x.get("points") or 0)):
            for g in [str(g) for g in pjug if str(g) in pj]:
                if g not in anclas.get(pid, {}) and g not in dec.get(pid, {}) and int(g) not in rec.get(pid, {}):
                    del pj[g]
                    quitados += 1
    h["totales"] = totales
    for pid, js in anclas.items():
        for g, v in js.items():
            puntos.setdefault(pid, {})[g] = v
    with open(F_HIST, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Reconstruido con {len(fotos)} fotos: {cambios} puntos cambiados o añadidos, {quitados} viejos sin cuadrar quitados, "
          f"rachas de la primera foto colocadas: {len(dec)}.")


def reparar():
    """Arregla el historial ya guardado sin conectarse: onces de la liga y racha comprobada de la última foto (jugadores.json)."""
    h = cargar(F_HIST, {"puntos": {}, "valor": {}})
    jug = (cargar(F_JUG, {}) or {}).get("jugadores") or []
    gw = ultima_jornada_cerrada()
    n = actualizar_puntos(h, jug, gw)
    with open(F_HIST, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Historial reparado: {n} puntos cambiados o añadidos (última jornada cerrada: {gw}).")


def main():
    if sys.argv[1:] == ["--reparar"]:
        reparar()
        return
    if sys.argv[1:] == ["--reconstruir"]:
        reconstruir()
        return
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            crudo = json.load(f)["data"]["players"]
        ahora = datetime.now(timezone.utc)
        local = True
    else:
        crudo = pedir_todo()
        ahora = datetime.now(timezone.utc)
        local = False
    if len(crudo) < (10 if len(sys.argv) > 1 else 100):
        print("[!] La lista de jugadores es demasiado corta: no se guarda nada.")
        sys.exit(1)

    jugadores = [limpiar(p) for p in crudo]
    gw = ultima_jornada_cerrada()
    try:
        from zoneinfo import ZoneInfo
        hoy = ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d")
    except Exception:
        hoy = ahora.strftime("%Y-%m-%d")

    # --- memoria acumulada ---
    h = cargar(F_HIST, {"puntos": {}, "valor": {}})
    puntos, valor = h.setdefault("puntos", {}), h.setdefault("valor", {})
    nuevos = actualizar_puntos(h, jugadores, gw)
    for j in jugadores:
        if j["value"]:
            vj = valor.setdefault(j["id"], {})
            vj[hoy] = j["value"]
            for d in sorted(vj)[:-DIAS_VALOR]:
                del vj[d]
    h["actualizado"] = hoy
    h["ultimaJornada"] = gw

    salida = {"updated": hoy, "updatedAt": ahora.isoformat(timespec="seconds"), "ultimaJornada": gw,
              "total": len(jugadores), "jugadores": jugadores}
    if local:
        print(f"(prueba) {len(jugadores)} jugadores leídos; no se escribe nada.")
        print(f"   última jornada cerrada según el calendario: {gw}; puntos nuevos para el historial: {nuevos}")
        return
    with open(F_JUG, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    with open(F_HIST, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Jugadores: {len(jugadores)} guardados; {nuevos} puntos nuevos en el historial (jornada {gw}).")


if __name__ == "__main__":
    codigo = 0
    try:
        main()
    except SystemExit as e:
        codigo = e.code if isinstance(e.code, int) else 1
    except Exception:
        import traceback
        traceback.print_exc()
        codigo = 1
    if not os.environ.get("GITHUB_ACTIONS") and len(sys.argv) == 1:
        try:
            input("\nPresiona ENTER para cerrar la ventana...")
        except (EOFError, RuntimeError, OSError):
            time.sleep(60)
    sys.exit(codigo)
