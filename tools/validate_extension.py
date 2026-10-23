#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Valida la extensión contra los límites de Chrome antes de publicar."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(ROOT, "extension")
errors = []


def need(path):
    if not os.path.exists(os.path.join(EXT, path)):
        errors.append("falta el archivo: " + path)


m = json.load(open(os.path.join(EXT, "manifest.json"), encoding="utf-8"))
assert m["manifest_version"] == 3
need(m["background"]["service_worker"])
need(m["action"]["default_popup"])
for size, p in m["icons"].items():
    need(p)
for cs in m["content_scripts"]:
    for p in cs["js"]:
        need(p)

total, regex = 0, 0
for rs in m["declarative_net_request"]["rule_resources"]:
    need(rs["path"])
    rules = json.load(open(os.path.join(EXT, rs["path"]), encoding="utf-8"))
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)) or min(ids) < 1:
        errors.append("ids inválidos en " + rs["id"])
    for r in rules:
        if r.get("priority", 1) < 1:
            errors.append("prioridad inválida en " + rs["id"])
            break
        c = r["condition"]
        if "regexFilter" in c:
            regex += 1
        for d in c.get("requestDomains", []):
            if d != d.lower() or not d.isascii() or " " in d:
                errors.append("dominio inválido en %s: %r" % (rs["id"], d))
                break
    if rs.get("enabled"):
        total += len(rules)
    print("%-10s %6d reglas" % (rs["id"], len(rules)))

if total > 30000:
    errors.append("reglas estáticas habilitadas (%d) superan el mínimo garantizado de Chrome (30000)" % total)
if regex > 1000:
    errors.append("demasiadas reglas regex: %d" % regex)
print("TOTAL habilitadas:", total, "| regex:", regex)

if errors:
    print("\nERRORES:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("Extensión válida")
