// AdBlyap — YouTube (mundo aislado): oculta anuncios, salta los que aparezcan y sincroniza el estado
(async () => {
  const root = document.documentElement;
  const host = location.hostname;

  let enabled = true;
  try {
    const s = await chrome.storage.local.get(["enabled", "whitelist"]);
    enabled = s.enabled !== false && !(s.whitelist || []).includes(host);
  } catch (e) { return; }
  root.dataset.adblyapYt = enabled ? "on" : "off";

  chrome.storage.onChanged.addListener(async () => {
    const s = await chrome.storage.local.get(["enabled", "whitelist"]);
    enabled = s.enabled !== false && !(s.whitelist || []).includes(host);
    root.dataset.adblyapYt = enabled ? "on" : "off";
    const st = document.getElementById("adblyap-yt-hide");
    if (st) st.disabled = !enabled;
  });

  // ---- CSS: oculta espacios publicitarios ----
  const style = document.createElement("style");
  style.id = "adblyap-yt-hide";
  style.textContent = `
    #masthead-ad, #player-ads, #panels ytd-ads-engagement-panel-content-renderer,
    ytd-ad-slot-renderer, ytd-in-feed-ad-layout-renderer, ytd-banner-promo-renderer,
    ytd-statement-banner-renderer, ytd-display-ad-renderer, ytd-promoted-sparkles-web-renderer,
    ytd-promoted-video-renderer, ytd-companion-slot-renderer, ytd-action-companion-ad-renderer,
    ytd-player-legacy-desktop-watch-ads-renderer, ytd-merch-shelf-renderer,
    ytd-rich-item-renderer:has(ytd-ad-slot-renderer),
    ytd-engagement-panel-section-list-renderer[target-id="engagement-panel-ads"],
    .ytp-ad-overlay-container, .ytp-ad-overlay-slot, .ytp-ad-image-overlay,
    .ytp-ad-text-overlay, .video-ads, .ytp-paid-content-overlay,
    .ytd-video-masthead-ad-v3-renderer, #related ytd-ad-slot-renderer {
      display: none !important;
    }`;
  (document.head || root).appendChild(style);
  style.disabled = !enabled;

  // ---- Saltar anuncios de video que logren cargarse ----
  let changed = false;
  const SKIP = [
    ".ytp-skip-ad-button", ".ytp-ad-skip-button", ".ytp-ad-skip-button-modern",
    ".ytp-ad-skip-button-container button", ".ytp-ad-overlay-close-button"
  ].join(",");

  function tick() {
    if (!enabled) return;
    const player = document.querySelector(".html5-video-player");
    if (!player) return;
    const video = player.querySelector("video.html5-main-video") || player.querySelector("video");
    if (!video) return;

    if (player.classList.contains("ad-showing")) {
      if (!changed) { changed = true; video.dataset.adblyapMuted = video.muted ? "1" : "0"; }
      video.muted = true;
      video.playbackRate = 16;
      if (isFinite(video.duration) && video.duration > 0) {
        try { video.currentTime = video.duration; } catch (e) {}
      }
      document.querySelectorAll(SKIP).forEach((b) => b.click());
    } else if (changed) {
      changed = false;
      video.playbackRate = 1;
      video.muted = video.dataset.adblyapMuted === "1";
    }
  }
  setInterval(tick, 250);
})();
