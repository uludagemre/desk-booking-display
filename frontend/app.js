const API_BASE = window.location.hostname === "localhost"
  ? "http://localhost:7071/api"
  : "/api";

async function getNegotiateToken() {
  const res = await fetch(`${API_BASE}/signalr/negotiate`, { method: "POST" });
  return res.json();
}

function applyDeskStatus(desks) {
  for (const [deskId, status] of Object.entries(desks)) {
    const el = document.querySelector(`[data-desk-id="${deskId}"]`);
    if (!el) continue;
    el.classList.remove("free", "booked", "unknown");
    el.classList.add(status);
  }
  document.getElementById("last-updated").textContent =
    `Last updated: ${new Date().toLocaleTimeString()}`;
}

async function loadInitialStatus() {
  try {
    const res = await fetch(`${API_BASE}/desks`);
    const desks = await res.json();
    const flat = Object.fromEntries(Object.entries(desks).map(([id, d]) => [id, d.status]));
    applyDeskStatus(flat);
  } catch (e) {
    console.error("Failed to load initial desk status", e);
  }
}

async function connectSignalR() {
  const { url } = await getNegotiateToken();
  const ws = new WebSocket(url);

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === "desk_status_update") {
      applyDeskStatus(msg.desks);
    }
  };

  ws.onclose = () => {
    document.getElementById("last-updated").textContent = "Disconnected — reconnecting...";
    setTimeout(connectSignalR, 3000);
  };
}

loadInitialStatus();
connectSignalR();
