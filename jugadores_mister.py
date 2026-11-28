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
  3. la racha de 5, solo si los puntos que ya se conocen confirman a qué jornada va cada valor.
Uso:  python jugadores_mister.py                 (pide la lista a Mister)
      python jugadores_mister.py respuesta.json  (prueba con una respuesta guardada, sin conectarse)
      python jugadores_mister.py --reparar       (arregla el historial ya guardado con los onces, sin conectarse)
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
    """Puntos de cada jugador en cada jornada cerrada según los onces de la liga: {id: {"j": puntos o None (no jugó)}}."""
    d = cargar(F_MISTER, {}) or {}
    out = {}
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
    jug, ahora, ya = {}, set(), time.time() - 3 * 3600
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
            tj[str(len(pe))] = [pe[-1][1], tot, part]
            ant = tj.get(str(len(pe) - 1))
            if ant and pe[-1][1] is not None:
                g = str(pe[-1][1])
                if g not in anclas.get(pid, {}):
                    pon(pid, g, (tot - ant[1]) if part > ant[2] else None)
                    seguros.setdefault(pid, set()).add(g)
        # 3. racha de 5, solo con el desplazamiento comprobado
        if gw is not None and j.get("streak"):
            # solo se compara con los onces y con lo sacado de los totales, no con el historial viejo (puede estar corrido)
            d = desplazamiento(j["streak"], gw, {**{g: v for g, v in puntos.get(pid, {}).items() if g in seguros.get(pid, ())}, **anclas.get(pid, {})}, {g for _, g in pe} or None)
            if d is not None:
                for i, v in enumerate(j["streak"]):
                    g = gw - (len(j["streak"]) - 1 - i) + d
                    if 1 <= g <= gw and str(g) not in anclas.get(pid, {}):
                        pon(pid, str(g), v if isinstance(v, (int, float)) else None)
    # 1. los onces mandan siempre (también arreglan lo que se guardó mal antes del 28/11)
    for pid, js in anclas.items():
        for g, v in js.items():
            pon(pid, g, v)
    return cambios


def cargar(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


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
