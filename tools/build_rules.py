#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera las listas de bloqueo de AdBlyap a partir de @adguard/dnr-rulesets.

Uso:
    npm install @adguard/dnr-rulesets
    python tools/build_rules.py [ruta/a/declarative]

Salidas:
    extension/rules/domains.json     (reglas DNR agrupadas: dominios, cualquier origen)
    extension/rules/domains3p.json   (reglas DNR agrupadas: dominios, solo terceros)
    extension/rules/patterns.json    (reglas DNR por ruta/comodín + excepciones)
    android/app/src/main/assets/hosts.txt       (dominios, uno por línea; prefijo "3 " = solo terceros)
    android/app/src/main/assets/hostpaths.txt   (host/ruta, uno por línea)

Datos: AdGuard Filters (GPL-3.0). Ver NOTICE.md.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SRC = os.path.join(ROOT, "node_modules", "@adguard", "dnr-rulesets", "dist",
                           "filters", "chromium-mv3", "declarative")
SRC = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC

# Filtros de AdGuard: 2 Base, 3 Tracking, 9 Español/Portugués, 11 Mobile Ads, 19 Popups
FILTERS = [2, 3, 9, 11, 19]

CHUNK = 8000            # dominios por regla agrupada
MAX_PATTERN_RULES = 24000
TYPES_OK = {"main_frame", "sub_frame", "stylesheet", "script", "image", "font", "object",
            "xmlhttprequest", "ping", "csp_report", "media", "websocket", "other"}

HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9\-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+$")
HOST_URLF = re.compile(r"^\|\|([a-z0-9.\-]+)\^?$")
HOSTPATH_URLF = re.compile(r"^\|\|([a-z0-9.\-]+)(/.*)$")

all_hosts, third_hosts, allowed_hosts = set(), set(), set()
pattern_rules = []        # (prioridad_orden, regla)
allow_rules = []
hostpaths = []            # android


def site_specific(c):
    return any(k in c for k in ("initiatorDomains", "excludedInitiatorDomains", "requestDomains",
                                "excludedRequestDomains", "regexFilter", "requestMethods",
                                "tabIds", "excludedResourceTypes"))


def clean_types(c):
    rt = c.get("resourceTypes")
    if rt is None:
        return None, True
    rt = [t for t in rt if t in TYPES_OK]
    return rt, bool(rt)


for fid in FILTERS:
    path = os.path.join(SRC, "ruleset_%d" % fid, "ruleset_%d.json" % fid)
    rules = json.load(open(path, encoding="utf-8"))[1:]   # [0] es metadato
    for r in rules:
        act = r["action"]["type"]
        c = r["condition"]
        if act not in ("block", "allow"):
            continue
        if site_specific(c):
            continue
        uf = c.get("urlFilter")
        if not uf or not uf.isascii():
            continue
        rt, ok = clean_types(c)
        if not ok:
            continue
        if rt and "main_frame" in rt:
            continue                          # nunca bloqueamos la navegación principal
        third = c.get("domainType") == "thirdParty"
        if c.get("domainType") == "firstParty":
            continue
        m = HOST_URLF.match(uf)

        if act == "allow":
            if m and HOST_RE.match(m.group(1)) and not rt and not third:
                allowed_hosts.add(m.group(1))
            elif len(allow_rules) < 3000:
                cond = {"urlFilter": uf}
                if rt:
                    cond["resourceTypes"] = rt
                if c.get("isUrlFilterCaseSensitive"):
                    cond["isUrlFilterCaseSensitive"] = True
                allow_rules.append({"action": {"type": "allow"}, "condition": cond})
            continue

        # ---- block ----
        if m and HOST_RE.match(m.group(1)) and not rt:
            (third_hosts if third else all_hosts).add(m.group(1))
            continue
        cond = {"urlFilter": uf}
        if rt:
            cond["resourceTypes"] = rt
        if third:
            cond["domainType"] = "thirdParty"
        if c.get("isUrlFilterCaseSensitive"):
            cond["isUrlFilterCaseSensitive"] = True
        pattern_rules.append({"action": {"type": "block"}, "condition": cond})
        # Android: solo prefijos literales host/ruta, sin tipos ni terceros
        hp = HOSTPATH_URLF.match(uf)
        if hp and not rt and not third:
            tail = hp.group(2).rstrip("^")
            if tail and not re.search(r"[*^|]", tail) and len(tail) > 3:
                hostpaths.append(hp.group(1) + tail)

# Lista base propia (ads.json / trackers.json): dominios que se bloquean completos
for name in ("ads.json", "trackers.json"):
    fp = os.path.join(ROOT, "extension", "rules", name)
    if os.path.exists(fp):
        for r in json.load(open(fp, encoding="utf-8")):
            for d in r["condition"].get("requestDomains", []):
                if d.isascii() and HOST_RE.match(d):
                    all_hosts.add(d)

# Excepciones genéricas: un host permitido sale de las listas de bloqueo
all_hosts -= allowed_hosts
third_hosts -= allowed_hosts
third_hosts -= all_hosts


def parents_blocked(h, pool):
    parts = h.split(".")
    return any(".".join(parts[i:]) in pool for i in range(1, len(parts) - 1))


# Quitar subdominios redundantes (el dominio padre ya bloquea todo)
all_hosts = {h for h in all_hosts if not parents_blocked(h, all_hosts)}
third_hosts = {h for h in third_hosts if not parents_blocked(h, all_hosts | third_hosts)}

# ---------- Extensión ----------
out = os.path.join(ROOT, "extension", "rules")
os.makedirs(out, exist_ok=True)


def write_grouped(name, hosts, third):
    hosts = sorted(hosts)
    rules = []
    for i in range(0, len(hosts), CHUNK):
        cond = {"requestDomains": hosts[i:i + CHUNK]}
        if third:
            cond["domainType"] = "thirdParty"
        rules.append({"id": len(rules) + 1, "priority": 1,
                      "action": {"type": "block"}, "condition": cond})
    json.dump(rules, open(os.path.join(out, name), "w", encoding="utf-8"),
              separators=(",", ":"))
    return len(rules)


n1 = write_grouped("domains.json", all_hosts, False)
n2 = write_grouped("domains3p.json", third_hosts, True)

# patrones: primero los de ruta literal (más específicos), tope de reglas
seen, final = set(), []
for r in pattern_rules:
    key = json.dumps(r["condition"], sort_keys=True)
    if key in seen:
        continue
    seen.add(key)
    final.append(r)
allow_seen = set()
allow_final = []
for r in allow_rules:
    key = json.dumps(r["condition"], sort_keys=True)
    if key not in allow_seen:
        allow_seen.add(key)
        allow_final.append(r)
final = final[:MAX_PATTERN_RULES - len(allow_final)]
patterns = []
for r in final:
    patterns.append({"id": len(patterns) + 1, "priority": 1, **r})
for r in allow_final:
    patterns.append({"id": len(patterns) + 1, "priority": 5, **r})
json.dump(patterns, open(os.path.join(out, "patterns.json"), "w", encoding="utf-8"),
          separators=(",", ":"))

# ---------- Android ----------
assets = os.path.join(ROOT, "android", "app", "src", "main", "assets")
os.makedirs(assets, exist_ok=True)
with open(os.path.join(assets, "hosts.txt"), "w", encoding="utf-8", newline="\n") as f:
    for h in sorted(all_hosts):
        f.write(h + "\n")
    for h in sorted(third_hosts):
        f.write("3 " + h + "\n")
hp_final = sorted(set(hostpaths))
with open(os.path.join(assets, "hostpaths.txt"), "w", encoding="utf-8", newline="\n") as f:
    for h in hp_final:
        f.write(h + "\n")

print("dominios (cualquier origen):", len(all_hosts), "->", n1, "reglas")
print("dominios (solo terceros):  ", len(third_hosts), "->", n2, "reglas")
print("reglas de patrón:", len(final), "bloqueo +", len(allow_final), "excepción")
print("excepciones de host aplicadas:", len(allowed_hosts))
print("rutas para Android:", len(hp_final))
tot = n1 + n2 + len(patterns)
print("TOTAL de reglas estáticas nuevas:", tot, "(límite garantizado por Chrome: 30000)")
