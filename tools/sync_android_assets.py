#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mantiene la app de Android sincronizada con la extensión (una sola fuente de verdad):
  - cosmetic.js  <- lista SELECTORS de extension/content.js
  - youtube.js   <- extension/youtube-main.js + tools/templates/youtube_android.js
  - iconos       <- logo/logo512.png
"""
import json
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "android", "app", "src", "main", "assets")
RES = os.path.join(ROOT, "android", "app", "src", "main", "res")
os.makedirs(ASSETS, exist_ok=True)

# ---- cosmetic.js ----
src = open(os.path.join(ROOT, "extension", "content.js"), encoding="utf-8").read()
block = re.search(r"const SELECTORS = \[(.*?)\n  \];", src, re.S).group(1)
block = re.sub(r"//[^\n]*", "", block)                          # quita comentarios
sels = re.findall(r"'((?:[^'\\]|\\.)*)'", block)
css = ",\n".join(sels) + " { display: none !important; visibility: hidden !important; " \
                         "height: 0 !important; min-height: 0 !important; }"
cos = """// AdBlyap (Android) — ocultado de elementos. Generado por tools/sync_android_assets.py
(function () {
  var WL = __WL__, ON = __ON__;
  var h = location.hostname.replace(/^www\\./, "");
  if (!ON || WL.indexOf(h) >= 0 || window.__adblyapCos) return;
  window.__adblyapCos = 1;
  var CSS = %s;
  function add() {
    var p = document.head || document.documentElement;
    if (!p) return false;
    var s = document.createElement("style");
    s.id = "adblyap-hide";
    s.textContent = CSS;
    p.appendChild(s);
    return true;
  }
  if (!add()) {
    var mo = new MutationObserver(function () { if (add()) mo.disconnect(); });
    mo.observe(document, { childList: true, subtree: true });
  }
})();
""" % json.dumps(css, ensure_ascii=False)
open(os.path.join(ASSETS, "cosmetic.js"), "w", encoding="utf-8", newline="\n").write(cos)

# ---- youtube.js ----
main = open(os.path.join(ROOT, "extension", "youtube-main.js"), encoding="utf-8").read()
main = main.replace('document.documentElement.dataset.adblyapYt === "off"', "false")
tpl = open(os.path.join(ROOT, "tools", "templates", "youtube_android.js"), encoding="utf-8").read()
open(os.path.join(ASSETS, "youtube.js"), "w", encoding="utf-8", newline="\n").write(
    tpl.replace("/*MAIN*/", main))

# ---- iconos ----
logo = Image.open(os.path.join(ROOT, "logo", "logo512.png")).convert("RGBA")
legacy = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
adaptive = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
for d, px in legacy.items():
    os.makedirs(os.path.join(RES, "mipmap-" + d), exist_ok=True)
    logo.resize((px, px), Image.LANCZOS).save(os.path.join(RES, "mipmap-" + d, "ic_launcher.png"))
for d, px in adaptive.items():
    canvas = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    inner = int(px * 0.62)                                      # zona segura del icono adaptable
    sh = logo.resize((inner, inner), Image.LANCZOS)
    canvas.paste(sh, ((px - inner) // 2, (px - inner) // 2), sh)
    canvas.save(os.path.join(RES, "mipmap-" + d, "ic_launcher_foreground.png"))
print("assets sincronizados")
