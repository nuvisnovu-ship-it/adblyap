// AdBlyap (Android) — YouTube: datos de anuncios + CSS + salto de anuncios que se cuelen
(function () {
  var WL = __WL__, ON = __ON__;
  var h = location.hostname.replace(/^www\./, "");
  if (!ON || WL.indexOf(h) >= 0 || window.__adblyapYt) return;
  window.__adblyapYt = 1;

/*MAIN*/

  var CSS = "#masthead-ad,#player-ads,ytd-ad-slot-renderer,ytd-in-feed-ad-layout-renderer," +
    "ytd-banner-promo-renderer,ytd-statement-banner-renderer,ytd-display-ad-renderer," +
    "ytd-promoted-sparkles-web-renderer,ytd-promoted-video-renderer,ytd-companion-slot-renderer," +
    "ytd-action-companion-ad-renderer,ytd-player-legacy-desktop-watch-ads-renderer,ytd-merch-shelf-renderer," +
    "ytm-promoted-sparkles-web-renderer,ytm-companion-ad-renderer,ytm-ad-slot-renderer," +
    "ytm-statement-banner-renderer,ytm-promoted-video-renderer,ytm-display-ad-renderer," +
    "ytm-in-feed-ad-layout-renderer,ytm-banner-promo-renderer," +
    "ytd-rich-item-renderer:has(ytd-ad-slot-renderer),ytm-rich-item-renderer:has(ytm-ad-slot-renderer)," +
    ".ytp-ad-overlay-container,.ytp-ad-overlay-slot,.ytp-ad-image-overlay,.ytp-ad-text-overlay," +
    ".video-ads,.ytp-paid-content-overlay,.ytd-video-masthead-ad-v3-renderer," +
    "ytd-engagement-panel-section-list-renderer[target-id=\"engagement-panel-ads\"]" +
    "{display:none!important}";
  function addStyle() {
    var p = document.head || document.documentElement;
    if (!p) return false;
    var s = document.createElement("style");
    s.id = "adblyap-yt-hide";
    s.textContent = CSS;
    p.appendChild(s);
    return true;
  }
  if (!addStyle()) {
    var mo = new MutationObserver(function () { if (addStyle()) mo.disconnect(); });
    mo.observe(document, { childList: true, subtree: true });
  }

  var changed = false;
  var SKIP = ".ytp-skip-ad-button,.ytp-ad-skip-button,.ytp-ad-skip-button-modern," +
    ".ytp-ad-skip-button-container button,.ytp-ad-overlay-close-button";
  function tick() {
    var player = document.querySelector(".html5-video-player");
    if (!player) return;
    var video = player.querySelector("video.html5-main-video") || player.querySelector("video");
    if (!video) return;
    if (player.classList.contains("ad-showing")) {
      if (!changed) { changed = true; video.dataset.adblyapMuted = video.muted ? "1" : "0"; }
      video.muted = true;
      video.playbackRate = 16;
      if (isFinite(video.duration) && video.duration > 0) {
        try { video.currentTime = video.duration; } catch (e) {}
      }
      document.querySelectorAll(SKIP).forEach(function (b) { b.click(); });
    } else if (changed) {
      changed = false;
      video.playbackRate = 1;
      video.muted = video.dataset.adblyapMuted === "1";
    }
  }
  setInterval(tick, 250);
})();
