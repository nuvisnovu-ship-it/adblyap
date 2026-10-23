# Avisos de terceros

Las listas de bloqueo de AdBlyap (`extension/rules/domains*.json`, `extension/rules/patterns.json`,
`android/app/src/main/assets/hosts.txt` y `hostpaths.txt`) se generan con `tools/build_rules.py`
a partir de **@adguard/dnr-rulesets** (filtros de AdGuard: Base, Tracking Protection,
Spanish/Portuguese, Mobile Ads y Popups), distribuido bajo **GPL-3.0**.

- Proyecto: https://github.com/AdguardTeam/AdguardFilters
- Paquete: https://www.npmjs.com/package/@adguard/dnr-rulesets

Por esa razón AdBlyap se distribuye bajo la licencia **GPL-3.0** (ver `LICENSE`).
Si redistribuyes AdBlyap (por ejemplo, publicándolo en una tienda), debes mantener esta licencia,
conservar este aviso y poner a disposición el código fuente.
