# AdBlyap — bloqueador de anuncios (Chrome / Edge, Manifest V3)

## Cómo instalarlo
1. Descomprime la carpeta.
2. Abre chrome://extensions (o edge://extensions).
3. Activa "Modo de desarrollador".
4. Pulsa "Cargar descomprimida" y elige la carpeta `adblyap`.

## Qué incluye
- rules/ads.json y rules/trackers.json: reglas de red (declarativeNetRequest) que bloquean
  dominios de anuncios y rastreadores de terceros.
- content.js: oculta contenedores de anuncios con CSS.
- youtube-main.js + youtube.js + rules/youtube.json: bloqueo específico de YouTube (limpia las respuestas del reproductor, oculta espacios publicitarios y salta anuncios que se cuelen).
- popup/: interruptor global, contador por pestaña y pausa por sitio.

## Cómo ampliarlo
- Añade dominios a rules/*.json (cada regla necesita un id único).
- Añade selectores a la lista SELECTORS de content.js.
- Para usar EasyList completa, convierte las listas al formato DNR (herramienta
  `@adguard/dnr-rulesets` o `abp2dnr`) y súmalas como nuevos rulesets en manifest.json.
  Chrome permite hasta 30 000 reglas estáticas garantizadas por extensión.
