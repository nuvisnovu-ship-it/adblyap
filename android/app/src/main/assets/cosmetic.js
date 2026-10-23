// AdBlyap (Android) — ocultado de elementos. Generado por tools/sync_android_assets.py
(function () {
  var WL = __WL__, ON = __ON__;
  var h = location.hostname.replace(/^www\./, "");
  if (!ON || WL.indexOf(h) >= 0 || window.__adblyapCos) return;
  window.__adblyapCos = 1;
  var CSS = "ins.adsbygoogle,\n[id^=\"google_ads\"],\n[id^=\"div-gpt-ad\"],\niframe[src*=\"doubleclick.net\"],\niframe[src*=\"googlesyndication.com\"],\niframe[id^=\"google_ads_iframe\"],\n[class~=\"ad-banner\"],\n[class~=\"ad-container\"],\n[class~=\"ad-slot\"],\n[class~=\"ad-wrapper\"],\n[class~=\"advert\"],\n[class~=\"advertisement\"],\n[class*=\"adsbox\"],\n[class*=\"sponsored-ad\"],\n[id~=\"ad-banner\"],\n[id~=\"ad-container\"],\n[id~=\"advertisement\"],\n[data-ad-slot],\n[data-ad-client],\n[data-google-query-id],\n[aria-label=\"Advertisement\"],\n[aria-label=\"Publicidad\"],\n[aria-label=\"Anuncio\"],\n.taboola,\n.OUTBRAIN,\n[id^=\"taboola-\"],\n[id^=\"outbrain\"],\ndiv[class*=\"popup-ad\"],\ndiv[class*=\"overlay-ad\"],\n[id^=\"google_ads_\"],\n[id^=\"gpt-\"],\n[id^=\"ad-slot\"],\n[id^=\"adslot\"],\n[id^=\"dfp-\"],\n[id^=\"aswift_\"],\n[id^=\"ezoic-pub-ad\"],\n[id^=\"mgid\"],\n[id^=\"revcontent\"],\n[id^=\"adngin-\"],\n[id^=\"amzn-assoc\"],\niframe[src*=\"adservice.\"],\niframe[src*=\"adnxs.com\"],\niframe[src*=\"criteo.\"],\niframe[src*=\"taboola.com\"],\niframe[src*=\"outbrain.com\"],\niframe[src*=\"pubmatic.com\"],\niframe[id^=\"aswift_\"],\niframe[title=\"Advertisement\"],\niframe[title=\"3rd party ad content\"],\n.adsbygoogle,\n.ad-box,\n.ad-block,\n.ad-unit,\n.ad-placement,\n.ad-leaderboard,\n.ad-sidebar,\n.ad-top,\n.ad-bottom,\n.advertising,\n.advertisement-box,\n.sponsored-content,\n.sponsor-box,\n.promoted-content,\n.native-ad,\n.nativead,\n.google-auto-placed,\n.mgid-container,\n.trc_related_container,\n.ob-widget,\n[data-ad],\n[data-ad-unit],\n[data-ad-name],\n[data-testid=\"ad\"],\n[data-testid=\"sponsored\"],\n[data-text-ad],\n[data-adblockkey],\n[aria-label=\"Sponsored\"],\n[aria-label=\"Patrocinado\"],\n[aria-label=\"advertisement\"],\n[aria-label=\"Ads\"],\namp-ad,\namp-embed[type=\"taboola\"],\ndiv[id*=\"ScriptRoot\"][id*=\"ad\"],\n.fc-ab-root,\n.adblock-notice { display: none !important; visibility: hidden !important; height: 0 !important; min-height: 0 !important; }";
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
