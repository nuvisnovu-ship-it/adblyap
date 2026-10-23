const $ = (id) => document.getElementById(id);

const send = (msg) => chrome.runtime.sendMessage(msg);

async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  let host = "";
  try {
    const u = new URL(tab.url);
    if (u.protocol === "http:" || u.protocol === "https:") host = u.hostname;
  } catch (e) {}

  const { enabled = true, whitelist = [] } =
    await chrome.storage.local.get(["enabled", "whitelist"]);

  $("global").checked = enabled;
  $("host").textContent = host || "Página no compatible";

  const btn = $("siteBtn");
  if (!host) { btn.disabled = true; }

  let paused = whitelist.includes(host);
  function render() {
    btn.textContent = paused ? "Reanudar en este sitio" : "Pausar en este sitio";
    btn.classList.toggle("paused", paused);
    $("status").textContent = !$("global").checked
      ? "Protección desactivada"
      : paused ? "Pausado en este sitio" : "Protección activa";
  }
  render();

  $("global").addEventListener("change", async (e) => {
    await send({ type: "setEnabled", value: e.target.checked });
    render();
  });

  btn.addEventListener("click", async () => {
    paused = !paused;
    await send({ type: "setSiteAllowed", host, allowed: paused });
    render();
    chrome.tabs.reload(tab.id);
  });

  const res = await send({ type: "getBlockedCount", tabId: tab.id });
  if (res && typeof res.count === "number") {
    $("count").textContent = res.count;
  } else {
    $("count").textContent = "–";
    $("countLabel").textContent = "contador no disponible";
  }
}
init();
