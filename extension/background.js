// AdBlyap — service worker (Manifest V3)
const RULESETS = ["ads", "trackers", "youtube", "domains", "domains3p", "patterns"];
const WL_BASE_ID = 100000; // ids de reglas dinámicas para la lista blanca

// ---------- Estado global (activar / desactivar) ----------
async function applyEnabled(enabled) {
  await chrome.declarativeNetRequest.updateEnabledRulesets(
    enabled
      ? { enableRulesetIds: RULESETS }
      : { disableRulesetIds: RULESETS }
  );
  await chrome.action.setBadgeText({ text: enabled ? "" : "OFF" });
  await chrome.action.setBadgeBackgroundColor({ color: "#6b7280" });
}

// ---------- Lista blanca por sitio ----------
function hostId(host) {
  // id numérico estable a partir del dominio
  let h = 0;
  for (const c of host) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return WL_BASE_ID + (h % 800000);
}

async function setSiteAllowed(host, allowed) {
  const id = hostId(host);
  const { whitelist = [] } = await chrome.storage.local.get("whitelist");
  const set = new Set(whitelist);
  if (allowed) set.add(host); else set.delete(host);
  await chrome.storage.local.set({ whitelist: [...set] });

  await chrome.declarativeNetRequest.updateDynamicRules({
    removeRuleIds: [id],
    addRules: allowed
      ? [{
          id,
          priority: 10,
          action: { type: "allowAllRequests" },
          condition: { requestDomains: [host], resourceTypes: ["main_frame", "sub_frame"] }
        }]
      : []
  });
}

// ---------- Mensajes desde el popup ----------
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  (async () => {
    if (msg.type === "setEnabled") {
      await chrome.storage.local.set({ enabled: msg.value });
      await applyEnabled(msg.value);
      sendResponse({ ok: true });
    } else if (msg.type === "setSiteAllowed") {
      await setSiteAllowed(msg.host, msg.allowed);
      sendResponse({ ok: true });
    } else if (msg.type === "getBlockedCount") {
      try {
        const { rulesMatchedInfo } =
          await chrome.declarativeNetRequest.getMatchedRules({ tabId: msg.tabId });
        sendResponse({ count: rulesMatchedInfo.length });
      } catch (e) {
        sendResponse({ count: null });
      }
    }
  })();
  return true; // respuesta asíncrona
});

// ---------- Instalación / arranque ----------
chrome.runtime.onInstalled.addListener(async () => {
  const { enabled = true } = await chrome.storage.local.get("enabled");
  await chrome.storage.local.set({ enabled });
  await applyEnabled(enabled);
});

chrome.runtime.onStartup.addListener(async () => {
  const { enabled = true } = await chrome.storage.local.get("enabled");
  await applyEnabled(enabled);
});
