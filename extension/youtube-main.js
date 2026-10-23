// AdBlyap — YouTube (mundo MAIN): quita los datos de anuncios de las respuestas del reproductor
(() => {
  const AD_KEYS = ["adPlacements", "playerAds", "adSlots", "adBreakHeartbeatParams"];
  const off = () => document.documentElement.dataset.adblyapYt === "off";

  function prune(o) {
    if (!o || typeof o !== "object") return o;
    for (const k of AD_KEYS) if (k in o) delete o[k];
    if (o.playerResponse) prune(o.playerResponse);
    if (Array.isArray(o)) o.forEach(prune);
    return o;
  }

  // 1) Respuesta inicial incrustada en la página
  let initial;
  try {
    Object.defineProperty(window, "ytInitialPlayerResponse", {
      configurable: true,
      get: () => initial,
      set: (v) => { initial = off() ? v : prune(v); }
    });
  } catch (e) {}

  // 2) JSON.parse (algunas respuestas se procesan así)
  const origParse = JSON.parse;
  JSON.parse = function (text, reviver) {
    const r = origParse.call(this, text, reviver);
    try {
      if (!off() && r && typeof r === "object" &&
          (r.adPlacements || r.playerAds || r.adSlots ||
           (r.playerResponse && (r.playerResponse.adPlacements || r.playerResponse.playerAds)))) {
        prune(r);
      }
    } catch (e) {}
    return r;
  };

  // 3) fetch hacia la API interna de YouTube
  const origFetch = window.fetch;
  window.fetch = async function (...args) {
    const res = await origFetch.apply(this, args);
    try {
      const url = typeof args[0] === "string" ? args[0] : (args[0] && args[0].url) || "";
      if (off() || !/\/youtubei\/v1\/(player|next|get_watch)/.test(url)) return res;
      const data = await res.clone().json();
      prune(data);
      return new Response(JSON.stringify(data), {
        status: res.status, statusText: res.statusText, headers: res.headers
      });
    } catch (e) {
      return res;
    }
  };
})();
