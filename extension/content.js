// AdBlyap — oculta elementos publicitarios (element hiding)
(async () => {
  const host = location.hostname;
  let state;
  try {
    state = await chrome.storage.local.get(["enabled", "whitelist"]);
  } catch (e) { return; }

  const enabled = state.enabled !== false;
  const whitelist = state.whitelist || [];
  if (!enabled || whitelist.includes(host)) return;

  const SELECTORS = [
    'ins.adsbygoogle',
    '[id^="google_ads"]', '[id^="div-gpt-ad"]',
    'iframe[src*="doubleclick.net"]', 'iframe[src*="googlesyndication.com"]',
    'iframe[id^="google_ads_iframe"]',
    '[class~="ad-banner"]', '[class~="ad-container"]', '[class~="ad-slot"]',
    '[class~="ad-wrapper"]', '[class~="advert"]', '[class~="advertisement"]',
    '[class*="adsbox"]', '[class*="sponsored-ad"]',
    '[id~="ad-banner"]', '[id~="ad-container"]', '[id~="advertisement"]',
    '[data-ad-slot]', '[data-ad-client]', '[data-google-query-id]',
    '[aria-label="Advertisement"]', '[aria-label="Publicidad"]', '[aria-label="Anuncio"]',
    '.taboola', '.OUTBRAIN', '[id^="taboola-"]', '[id^="outbrain"]',
    'div[class*="popup-ad"]', 'div[class*="overlay-ad"]',
    // redes y widgets de contenido patrocinado
    '[id^="google_ads_"]', '[id^="gpt-"]', '[id^="ad-slot"]', '[id^="adslot"]',
    '[id^="dfp-"]', '[id^="aswift_"]', '[id^="ezoic-pub-ad"]', '[id^="mgid"]',
    '[id^="revcontent"]', '[id^="adngin-"]', '[id^="amzn-assoc"]',
    'iframe[src*="adservice."]', 'iframe[src*="adnxs.com"]', 'iframe[src*="criteo."]',
    'iframe[src*="taboola.com"]', 'iframe[src*="outbrain.com"]', 'iframe[src*="pubmatic.com"]',
    'iframe[id^="aswift_"]', 'iframe[title="Advertisement"]', 'iframe[title="3rd party ad content"]',
    '.adsbygoogle', '.ad-box', '.ad-block', '.ad-unit', '.ad-placement', '.ad-leaderboard',
    '.ad-sidebar', '.ad-top', '.ad-bottom', '.advertising', '.advertisement-box',
    '.sponsored-content', '.sponsor-box', '.promoted-content', '.native-ad', '.nativead',
    '.google-auto-placed', '.mgid-container', '.trc_related_container', '.ob-widget',
    '[data-ad]', '[data-ad-unit]', '[data-ad-name]', '[data-testid="ad"]', '[data-testid="sponsored"]',
    '[data-text-ad]', '[data-adblockkey]', '[aria-label="Sponsored"]', '[aria-label="Patrocinado"]',
    '[aria-label="advertisement"]', '[aria-label="Ads"]', 'amp-ad', 'amp-embed[type="taboola"]',
    'div[id*="ScriptRoot"][id*="ad"]', '.fc-ab-root', '.adblock-notice'
  ];

  const css = SELECTORS.join(",\n") +
    " { display: none !important; visibility: hidden !important; height: 0 !important; min-height: 0 !important; }";

  const style = document.createElement("style");
  style.id = "adblyap-hide";
  style.textContent = css;
  (document.head || document.documentElement).appendChild(style);
})();
