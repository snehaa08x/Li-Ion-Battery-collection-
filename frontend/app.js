const STAGES = ["COLLECTED", "RECORDED", "SORTED", "TRANSPORTED", "RECEIVED", "RECYCLED"];
const STATUS_BADGE = {
  COLLECTED: "badge-sky",
  RECORDED: "badge-sky",
  SORTED: "badge-amber",
  TRANSPORTED: "badge-purple",
  RECEIVED: "badge-amber",
  RECYCLED: "badge-green",
  pending: "badge-amber",
  approved: "badge-sky",
  collected: "badge-green",
  rejected: "badge-red",
  active: "badge-green",
  full: "badge-red",
  maintenance: "badge-amber",
  NORMAL: "badge-green",
  WARM: "badge-amber",
  CRITICAL: "badge-red",
  BATCH: "badge-sky",
  REQUEST: "badge-purple",
  TELEMETRY: "badge-green",
};

const state = {
  token: localStorage.getItem("liion_token") || "",
  user: JSON.parse(localStorage.getItem("liion_user") || "null"),
  points: [],
  batches: [],
  requests: [],
  shipments: [],
  dashboard: null,
  liveData: null,
  dataVersion: 0,
  map: null,
  layers: {},
  pointMarkers: {},
  pickingCoords: false,
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function toast(msg, isError = false) {
  const el = $("#toast");
  el.textContent = msg;
  el.style.borderLeftColor = isError ? "var(--danger)" : "var(--primary)";
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function api(url, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  const res = await fetch(url, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

function badge(text) {
  return `<span class="badge ${STATUS_BADGE[text] || "badge-sky"}">${text}</span>`;
}

function haversineKm(lat1, lon1, lat2, lon2) {
  const r = 6371;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function generateQrSvg(code) {
  let hash = 2166136261;
  for (let i = 0; i < code.length; i++) {
    hash ^= code.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  const size = 9;
  let cells = "";
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const isCorner = (x < 3 && y < 3) || (x > 5 && y < 3) || (x < 3 && y > 5);
      const bit = ((hash >> ((x + y * 3) % 24)) ^ (x * 7 + y * 13)) & 1;
      if (isCorner || bit) {
        cells += `<rect x="${x * 6 + 4}" y="${y * 6 + 4}" width="5" height="5" rx="1" fill="#0f172a"/>`;
      }
    }
  }
  return `<svg width="62" height="62" viewBox="0 0 62 62" xmlns="http://www.w3.org/2000/svg">${cells}</svg>`;
}

// ---------------- AUTH & NAVIGATION ----------------
function updateAuthUI() {
  const bar = $("#authBar");
  if (state.user) {
    bar.innerHTML = `
      <div class="user-pill">
        <span>${state.user.name}</span>
        ${badge(state.user.role.toUpperCase())}
      </div>
      <button class="btn btn-outline btn-sm" id="logoutBtn">Logout</button>
    `;
    $("#logoutBtn").onclick = () => {
      state.token = "";
      state.user = null;
      localStorage.removeItem("liion_token");
      localStorage.removeItem("liion_user");
      updateAuthUI();
      switchTab("overview");
      refreshAll();
      toast("Signed out");
    };
  } else {
    bar.innerHTML = `<button class="btn btn-primary btn-sm" id="openAuthBtn">Sign In / Demo</button>`;
    $("#openAuthBtn").onclick = () => $("#authModal").classList.remove("hidden");
  }

  $$(".tab-btn").forEach((btn) => {
    const allowed = btn.dataset.roles ? btn.dataset.roles.split(",") : null;
    btn.style.display = !allowed || (state.user && allowed.includes(state.user.role)) ? "" : "none";
  });
}

function switchTab(tabId) {
  $$(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
  $$(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabId}`));
  if (tabId === "gis") {
    initMap();
    setTimeout(() => {
      state.map?.invalidateSize();
      renderMapLayers();
    }, 80);
  }
  if (tabId === "monitor" && state.liveData) renderLiveMonitor();
}

function initAuthEvents() {
  $("#closeAuthBtn").onclick = () => $("#authModal").classList.add("hidden");
  $("#toggleAuthMode").onclick = () => {
    const isLogin = !$("#loginForm").classList.contains("hidden");
    $("#loginForm").classList.toggle("hidden", isLogin);
    $("#registerForm").classList.toggle("hidden", !isLogin);
    $("#authModalTitle").textContent = isLogin ? "Create Citizen Account" : "Sign In";
    $("#toggleAuthMode").textContent = isLogin ? "Already registered? Sign In" : "New citizen? Create an account";
  };

  $$(".demo-login").forEach((btn) => {
    btn.onclick = async () => {
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email: btn.dataset.email, password: "demo123" }),
        });
        setSession(res);
      } catch (e) {
        toast(e.message, true);
      }
    };
  });

  $("#loginForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await api("/api/auth/login", { method: "POST", body: JSON.stringify(Object.fromEntries(fd)) });
      setSession(res);
    } catch (err) {
      toast(err.message, true);
    }
  };

  $("#registerForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await api("/api/auth/register", { method: "POST", body: JSON.stringify(Object.fromEntries(fd)) });
      setSession(res);
    } catch (err) {
      toast(err.message, true);
    }
  };
}

function setSession(res) {
  state.token = res.token;
  state.user = res.user;
  localStorage.setItem("liion_token", res.token);
  localStorage.setItem("liion_user", JSON.stringify(res.user));
  $("#authModal").classList.add("hidden");
  updateAuthUI();
  const roleDefault = { citizen: "citizen", staff: "staff", recycler: "recycler", admin: "admin" }[res.user.role] || "overview";
  switchTab(roleDefault);
  refreshAll();
  toast(`Welcome, ${res.user.name}`);
}

// ---------------- OVERVIEW & TRACEABILITY ----------------
function renderOverview() {
  const d = state.dashboard;
  if (!d) return;
  const t = d.totals;
  $("#kpiGrid").innerHTML = [
    ["Total Batches", t.total_batches, `${t.total_batteries} battery units`],
    ["Collected Weight", `${t.total_weight_kg.toFixed(1)} kg`, `${t.collection_centres} collection hubs`],
    ["Recovered Material", `${t.total_recovered_kg.toFixed(1)} kg`, `${t.recyclers} authorized recyclers`],
    ["Active Shipments", t.active_shipments, `${t.pending_requests} pending pickup requests`],
  ]
    .map(([l, v, s]) => `<div class="kpi-card"><div class="kpi-label">${l}</div><div class="kpi-value">${v}</div><div class="kpi-sub">${s}</div></div>`)
    .join("");

  const counts = Object.fromEntries(d.status_counts.map((s) => [s.status, s.count]));
  $("#workflowStrip").innerHTML = STAGES.map(
    (st, i) => `
      <div class="wf-step">
        <div class="wf-num">0${i + 1}</div>
        <div class="wf-name">${st}</div>
        <div class="wf-count">${counts[st] || 0} batch(es)</div>
      </div>`
  ).join("");

  const filter = $("#batchStatusFilter").value;
  const list = filter ? state.batches.filter((b) => b.status === filter) : state.batches;
  $("#overviewBatchesBody").innerHTML =
    list
      .map(
        (b) => `
      <tr>
        <td><strong>${b.batch_code}</strong></td>
        <td>${b.battery_type}</td>
        <td>${b.total_quantity} u / ${b.total_weight_kg} kg</td>
        <td>${b.point_name}</td>
        <td>${badge(b.status)}</td>
        <td><button class="btn btn-outline btn-sm" onclick="traceBatch('${b.batch_code}')">Trace</button></td>
      </tr>`
      )
      .join("") || `<tr><td colspan="6" class="muted">No batches found</td></tr>`;
}

window.traceBatch = async function (code, jumpToOverview = false) {
  try {
    const data = await api(`/api/batches/${encodeURIComponent(code)}`);
    const b = data.batch;
    $("#traceBadge").textContent = b.batch_code;
    const shipHtml = data.shipment
      ? `<div><strong>Shipment:</strong> ${data.shipment.vehicle_no} (${data.shipment.status}) → ${data.shipment.destination_name}</div>`
      : "";
    const recHtml = data.recycling_record
      ? `<div class="mt-1"><strong>Recovery Certificate:</strong> ${data.recycling_record.certificate_no} • ${data.recycling_record.recovery_method} (${data.recycling_record.material_recovered_kg} kg recovered) — <em>${data.recycling_record.outcome}</em></div>`
      : "";

    $("#traceDetailBody").innerHTML = `
      <div class="trace-top-row">
        <div class="trace-meta-grid">
          <div><span class="muted">Status</span><br/>${badge(b.status)}</div>
          <div><span class="muted">Origin Point</span><br/><strong>${b.point_name}</strong></div>
          <div><span class="muted">Battery Type</span><br/>${b.battery_type}</div>
          <div><span class="muted">Payload</span><br/>${b.total_quantity} units (${b.total_weight_kg} kg)</div>
        </div>
        <div class="qr-card" title="Traceable QR ID">
          ${generateQrSvg(b.batch_code)}
          <span>${b.batch_code}</span>
        </div>
      </div>
      ${shipHtml}
      ${recHtml}
      <div class="timeline">
        ${data.audit_logs
          .map(
            (a) => `
          <div class="tl-item">
            <div class="tl-head"><span>${a.status}</span><span class="muted">${a.timestamp}</span></div>
            <div class="tl-meta">${a.remarks} — <em>${a.user_name} (${a.user_role})</em></div>
          </div>`
          )
          .join("")}
      </div>
    `;
    if (jumpToOverview) {
      switchTab("overview");
      $("#traceDetailCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  } catch (err) {
    toast(err.message, true);
  }
};

// ---------------- GIS MAP ----------------
function initMap() {
  if (state.map) return;
  state.map = L.map("gisMap").setView([18.56, 73.92], 11);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(state.map);

  ["centres", "recyclers", "requests", "batches", "routes", "coverage", "pin", "planned"].forEach((k) => {
    state.layers[k] = L.layerGroup().addTo(state.map);
  });

  state.map.on("click", (e) => {
    if (state.pickingCoords) {
      $("#newPointLat").value = e.latlng.lat.toFixed(4);
      $("#newPointLng").value = e.latlng.lng.toFixed(4);
      state.pickingCoords = false;
      toast(`Picked coordinates: ${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`);
      switchTab("admin");
      return;
    }
    findNearestPoints(e.latlng.lat, e.latlng.lng);
  });
}

function renderMapLayers() {
  if (!state.map) return;
  Object.entries(state.layers).forEach(([k, l]) => {
    if (k !== "planned") l.clearLayers();
  });
  state.pointMarkers = {};

  const enabled = new Set($$(".gis-layer:checked").map((c) => c.value));
  const statusFilter = $("#gisStatusFilter").value;

  state.points.forEach((p) => {
    if (statusFilter && p.status !== statusFilter) return;
    const isCentre = p.point_type === "collection_centre";
    if (isCentre && !enabled.has("centres")) return;
    if (!isCentre && !enabled.has("recyclers")) return;

    const color = isCentre ? (p.status === "full" ? "#dc2626" : p.status === "maintenance" ? "#d97706" : "#059669") : "#0284c7";
    const marker = L.circleMarker([p.latitude, p.longitude], {
      radius: isCentre ? 9 : 11,
      color,
      fillColor: color,
      fillOpacity: 0.88,
      weight: 2,
    }).bindPopup(`
      <strong>${p.name}</strong><br/>
      Type: ${isCentre ? "Collection Centre" : "Authorized Recycler"}<br/>
      Status: <b>${p.status.toUpperCase()}</b><br/>
      Load: ${p.current_load_kg} / ${p.capacity_kg} kg<br/>
      Address: ${p.address}<br/>
      ${isCentre && p.status !== "maintenance" ? `<button onclick="selectPointForRequest(${p.point_id})" style="margin-top:6px;padding:4px 8px;cursor:pointer;">Select for Drop-off</button>` : ""}
    `);
    marker.addTo(state.layers[isCentre ? "centres" : "recyclers"]);
    state.pointMarkers[p.point_id] = marker;

    if (enabled.has("coverage")) {
      L.circle([p.latitude, p.longitude], {
        radius: (p.coverage_radius_km || 5) * 1000,
        color,
        fillOpacity: 0.07,
        weight: 1,
      }).addTo(state.layers.coverage);
    }
  });

  if (enabled.has("requests")) {
    state.requests.forEach((r) => {
      if (!r.latitude) return;
      L.circleMarker([r.latitude + 0.002, r.longitude + 0.002], {
        radius: 6,
        color: "#d97706",
        fillColor: "#d97706",
        fillOpacity: 0.9,
      })
        .bindPopup(`<strong>Pickup Req #${r.request_id}</strong><br/>${r.battery_type} (${r.quantity}x, ${r.condition})<br/>Status: ${r.status}`)
        .addTo(state.layers.requests);
    });
  }

  if (enabled.has("batches")) {
    state.batches.forEach((b) => {
      const lat = b.status === "RECEIVED" || b.status === "RECYCLED" ? b.recycler_lat || b.point_lat : b.point_lat;
      const lng = b.status === "RECEIVED" || b.status === "RECYCLED" ? b.recycler_lng || b.point_lng : b.point_lng;
      L.circleMarker([lat - 0.002, lng - 0.002], {
        radius: 6,
        color: "#7c3aed",
        fillColor: "#7c3aed",
        fillOpacity: 0.9,
      })
        .bindPopup(`<strong>${b.batch_code}</strong><br/>${b.battery_type} (${b.total_weight_kg} kg)<br/>Status: <b>${b.status}</b>`)
        .addTo(state.layers.batches);
    });
  }

  if (enabled.has("routes")) {
    state.shipments.forEach((s) => {
      L.polyline(
        [
          [s.pickup_lat, s.pickup_lng],
          [s.dest_lat, s.dest_lng],
        ],
        {
          color: s.status === "in_transit" ? "#d97706" : "#0284c7",
          weight: 3,
          dashArray: s.status === "in_transit" ? "6, 6" : null,
        }
      )
        .bindPopup(`<strong>Shipment ${s.batch_code}</strong><br/>${s.pickup_name} → ${s.destination_name}<br/>Vehicle: ${s.vehicle_no} (${s.status})`)
        .addTo(state.layers.routes);
    });
  }
}

window.focusPointOnMap = function (pointId) {
  const p = state.points.find((x) => x.point_id === pointId);
  if (!p) return;
  switchTab("gis");
  setTimeout(() => {
    state.map.setView([p.latitude, p.longitude], 14);
    state.pointMarkers[pointId]?.openPopup();
  }, 120);
};

async function findNearestPoints(lat, lng) {
  initMap();
  state.layers.pin.clearLayers();
  L.marker([lat, lng]).bindPopup("Your Selected Location").addTo(state.layers.pin).openPopup();
  const data = await api(`/api/points?type=collection_centre&lat=${lat}&lng=${lng}`);
  $("#nearestList").innerHTML = data.points
    .map(
      (p) => `
      <div class="nearest-item" onclick="focusPointOnMap(${p.point_id})">
        <div style="display:flex;justify-content:space-between;">
          <strong>${p.name}</strong>
          <span class="badge badge-green">${p.distance_km} km</span>
        </div>
        <div class="muted">${p.address} • ${p.status.toUpperCase()}</div>
      </div>`
    )
    .join("");
}

function planOptimalPickupRoute() {
  initMap();
  state.layers.planned.clearLayers();
  const centres = state.points.filter((p) => p.point_type === "collection_centre" && p.current_load_kg > 0);
  const recyclers = state.points.filter((p) => p.point_type === "authorized_recycler" && p.status === "active");
  if (!centres.length || !recyclers.length) {
    return toast("Need active collection hubs and a recycler to plan a route", true);
  }

  // Nearest-neighbor tour starting from highest-load hub, ending at closest recycler
  const remaining = [...centres].sort((a, b) => b.current_load_kg - a.current_load_kg);
  const route = [remaining.shift()];
  let totalKm = 0;

  while (remaining.length) {
    const last = route[route.length - 1];
    let bestIdx = 0;
    let bestD = Infinity;
    remaining.forEach((c, idx) => {
      const d = haversineKm(last.latitude, last.longitude, c.latitude, c.longitude);
      if (d < bestD) {
        bestD = d;
        bestIdx = idx;
      }
    });
    totalKm += bestD;
    route.push(remaining.splice(bestIdx, 1)[0]);
  }

  const lastHub = route[route.length - 1];
  let bestRec = recyclers[0];
  let bestRecD = Infinity;
  recyclers.forEach((r) => {
    const d = haversineKm(lastHub.latitude, lastHub.longitude, r.latitude, r.longitude);
    if (d < bestRecD) {
      bestRecD = d;
      bestRec = r;
    }
  });
  totalKm += bestRecD;
  route.push(bestRec);

  const latlngs = route.map((p) => [p.latitude, p.longitude]);
  const poly = L.polyline(latlngs, { color: "#059669", weight: 4, dashArray: "8, 6" }).addTo(state.layers.planned);
  state.map.fitBounds(poly.getBounds(), { padding: [30, 30] });

  const box = $("#routePlanInfo");
  box.classList.remove("hidden");
  box.innerHTML = `<strong>Optimal Pickup Route (${totalKm.toFixed(1)} km):</strong><br/>` + route.map((p, i) => `${i + 1}. ${p.name}`).join(" → ");
}

window.selectPointForRequest = function (pointId) {
  if (!state.user) {
    $("#authModal").classList.remove("hidden");
    return toast("Please sign in to submit a collection request");
  }
  $("#reqPointSelect").value = pointId;
  switchTab("citizen");
};

// ---------------- ROLE PORTALS ----------------
function populatePointSelects() {
  const centres = state.points.filter((p) => p.point_type === "collection_centre");
  const all = state.points;
  $("#reqPointSelect").innerHTML = centres
    .map((p) => `<option value="${p.point_id}" ${p.status === "maintenance" ? "disabled" : ""}>${p.name} (${p.status.toUpperCase()})</option>`)
    .join("");
  $("#batchPointSelect").innerHTML = centres.map((p) => `<option value="${p.point_id}">${p.name} (${p.status})</option>`).join("");
  if ($("#telemetryPointSelect"))
    $("#telemetryPointSelect").innerHTML = all.map((p) => `<option value="${p.point_id}">${p.name}</option>`).join("");
}

function renderCitizen() {
  if (!state.user) return;
  $("#citizenReqCount").textContent = state.requests.length;
  $("#citizenRequestsBody").innerHTML =
    state.requests
      .map(
        (r) => `
        <tr>
          <td>#${r.request_id}</td>
          <td>${r.point_name}</td>
          <td>${r.battery_type} (${r.condition})</td>
          <td>${r.quantity}</td>
          <td>${badge(r.status)}</td>
          <td>${
            r.batch_code
              ? `<button class="btn btn-outline btn-sm" onclick="traceBatch('${r.batch_code}', true)">${r.batch_code} (${r.batch_status})</button>`
              : `<span class="muted small">${r.created_at.slice(0, 10)}</span>`
          }</td>
        </tr>`
      )
      .join("") || `<tr><td colspan="6" class="muted">No requests submitted yet</td></tr>`;
}

function renderStaff() {
  if (!state.user || !["staff", "admin"].includes(state.user.role)) return;

  $("#staffRequestsBody").innerHTML =
    state.requests
      .map(
        (r) => `
        <tr>
          <td>${r.user_name}</td>
          <td>${r.point_name}</td>
          <td>${r.battery_type} • ${r.quantity}x (${r.condition})</td>
          <td>${badge(r.status)}</td>
          <td>
            ${
              r.status === "pending"
                ? `<button class="btn btn-sky btn-sm" onclick="setReqStatus(${r.request_id},'approved')">Approve</button>
                   <button class="btn btn-danger btn-sm" onclick="setReqStatus(${r.request_id},'rejected')">Reject</button>`
                : ""
            }
            ${r.status === "approved" ? `<button class="btn btn-primary btn-sm" onclick="setReqStatus(${r.request_id},'collected')">Mark Collected</button>` : ""}
          </td>
        </tr>`
      )
      .join("") || `<tr><td colspan="5" class="muted">No requests</td></tr>`;

  const openReqs = state.requests.filter((r) => r.status === "approved" || r.status === "pending");
  $("#linkRequestSelect").innerHTML =
    `<option value="">-- Direct Walk-in / Aggregate Batch --</option>` +
    openReqs.map((r) => `<option value="${r.request_id}">#${r.request_id} - ${r.user_name} (${r.battery_type} x${r.quantity})</option>`).join("");

  $("#staffBatchesBody").innerHTML = state.batches
    .map((b) => {
      let action = `<span class="muted small">At Recycler / Done</span>`;
      if (b.status === "RECORDED") {
        action = `<button class="btn btn-amber btn-sm" onclick="advanceSimple(${b.batch_id},'SORTED')">Mark Sorted</button>`;
      } else if (b.status === "SORTED") {
        action = `<button class="btn btn-primary btn-sm" onclick="openDispatchModal(${b.batch_id},'${b.batch_code}')">Dispatch to Recycler</button>`;
      }
      return `
        <tr>
          <td><strong>${b.batch_code}</strong></td>
          <td>${b.point_name}</td>
          <td>${b.battery_type} • ${b.total_quantity}u (${b.total_weight_kg} kg)</td>
          <td>${badge(b.status)}</td>
          <td>${action}</td>
        </tr>`;
    })
    .join("");
}

function renderRecycler() {
  if (!state.user || !["recycler", "admin"].includes(state.user.role)) return;
  const list = state.batches.filter((b) => ["TRANSPORTED", "RECEIVED", "RECYCLED"].includes(b.status));
  $("#recyclerBatchesBody").innerHTML =
    list
      .map((b) => {
        let action = `<span class="badge badge-green">Completed</span>`;
        if (b.status === "TRANSPORTED") {
          action = `<button class="btn btn-sky btn-sm" onclick="advanceSimple(${b.batch_id},'RECEIVED')">Confirm Receipt</button>`;
        } else if (b.status === "RECEIVED") {
          action = `<button class="btn btn-primary btn-sm" onclick="openRecycleModal(${b.batch_id},'${b.batch_code}',${b.total_weight_kg})">Record Outcome</button>`;
        }
        return `
          <tr>
            <td><strong>${b.batch_code}</strong></td>
            <td>${b.point_name}</td>
            <td>${b.recycler_name || "Assigned"}</td>
            <td>${b.battery_type} • ${b.total_weight_kg} kg</td>
            <td>${badge(b.status)}</td>
            <td>${action}</td>
          </tr>`;
      })
      .join("") || `<tr><td colspan="6" class="muted">No incoming or processed batches</td></tr>`;
}

async function renderAdmin() {
  if (!state.user || state.user.role !== "admin" || !state.dashboard) return;
  const d = state.dashboard;

  $("#adminAlertsBox").innerHTML = d.alerts.length
    ? d.alerts.map((a) => `<div class="alert-box ${a.level}"><strong>${a.title}</strong><div class="muted small">${a.detail}</div></div>`).join("")
    : `<div class="muted">All hubs operating normally. No pending alerts.</div>`;

  const maxType = Math.max(1, ...d.by_type.map((x) => x.weight_kg));
  $("#chartByType").innerHTML = d.by_type
    .map(
      (x) => `
      <div class="bar-row">
        <div class="bar-label"><span>${x.type} (${x.quantity} units)</span><strong>${x.weight_kg} kg</strong></div>
        <div class="bar-track"><div class="bar-fill" style="width:${(x.weight_kg / maxType) * 100}%"></div></div>
      </div>`
    )
    .join("");

  $("#chartByPoint").innerHTML = d.by_point
    .map((p) => {
      const pct = Math.min(100, Math.round((p.current_load_kg / p.capacity_kg) * 100));
      return `
        <div class="bar-row">
          <div class="bar-label"><span>${p.name}</span><strong>${p.current_load_kg}/${p.capacity_kg} kg (${pct}%)</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%;${pct >= 85 ? "background:var(--danger)" : ""}"></div></div>
        </div>`;
    })
    .join("");

  $("#adminPointsBody").innerHTML = state.points
    .map(
      (p) => `
      <tr>
        <td><strong>${p.name}</strong><div class="muted small">${p.address}</div></td>
        <td>${p.point_type === "collection_centre" ? "Collection Centre" : "Authorized Recycler"}</td>
        <td>${p.current_load_kg} / ${p.capacity_kg} kg</td>
        <td>
          <select onchange="updatePointStatus(${p.point_id}, this.value)">
            ${["active", "full", "maintenance"].map((st) => `<option value="${st}" ${p.status === st ? "selected" : ""}>${st}</option>`).join("")}
          </select>
        </td>
        <td><button class="btn btn-outline btn-sm" onclick="focusPointOnMap(${p.point_id})">View Map</button></td>
      </tr>`
    )
    .join("");

  $("#adminRecyclingBody").innerHTML =
    (d.recycling_records || [])
      .map((r) => {
        const rate = r.input_weight_kg ? Math.round((r.material_recovered_kg / r.input_weight_kg) * 100) : 0;
        return `
        <tr>
          <td><strong>${r.certificate_no}</strong></td>
          <td><button class="link-btn" onclick="traceBatch('${r.batch_code}', true)">${r.batch_code}</button></td>
          <td>${r.recycler_name}</td>
          <td>${r.recovery_method}</td>
          <td>${r.material_recovered_kg} / ${r.input_weight_kg} kg (${rate}%)</td>
          <td>${r.outcome}</td>
        </tr>`;
      })
      .join("") || `<tr><td colspan="6" class="muted">No recycling certificates issued yet</td></tr>`;

  const usersRes = await api("/api/users");
  $("#adminUsersBody").innerHTML = usersRes.users
    .map(
      (u) => `
      <tr>
        <td>${u.name}</td>
        <td>${u.email}</td>
        <td>${badge(u.role)}</td>
        <td>
          <select onchange="changeUserRole(${u.user_id}, this.value)">
            ${["citizen", "staff", "recycler", "admin"].map((r) => `<option value="${r}" ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}
          </select>
        </td>
      </tr>`
    )
    .join("");
}

// ---------------- ACTION HANDLERS ----------------
window.setReqStatus = async function (id, status) {
  try {
    await api(`/api/requests/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    toast(`Request #${id} marked ${status}`);
    refreshAll();
  } catch (e) {
    toast(e.message, true);
  }
};

window.advanceSimple = async function (batchId, status) {
  try {
    await api(`/api/batches/${batchId}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
    toast(`Batch updated to ${status}`);
    refreshAll();
  } catch (e) {
    toast(e.message, true);
  }
};

window.openDispatchModal = function (batchId, code) {
  const recyclers = state.points.filter((p) => p.point_type === "authorized_recycler");
  $("#actionModalTitle").textContent = `Dispatch ${code} to Recycler`;
  $("#actionModalForm").innerHTML = `
    <div class="form-group span-2">
      <label>Authorized Recycler</label>
      <select name="recycler_id" required>
        ${recyclers.map((r) => `<option value="${r.point_id}">${r.name}</option>`).join("")}
      </select>
    </div>
    <div class="form-group">
      <label>Vehicle Number</label>
      <input type="text" name="vehicle_no" value="MH-12-EV-4091" required />
    </div>
    <div class="form-group">
      <label>Driver Name</label>
      <input type="text" name="driver_name" value="Ramesh Kulkarni" required />
    </div>
    <div class="span-2">
      <button type="submit" class="btn btn-primary full-width">Confirm Dispatch</button>
    </div>
  `;
  $("#actionModalForm").onsubmit = async (e) => {
    e.preventDefault();
    const payload = { status: "TRANSPORTED", ...Object.fromEntries(new FormData(e.target)) };
    try {
      await api(`/api/batches/${batchId}/status`, { method: "PATCH", body: JSON.stringify(payload) });
      $("#actionModal").classList.add("hidden");
      toast(`${code} dispatched`);
      refreshAll();
    } catch (err) {
      toast(err.message, true);
    }
  };
  $("#actionModal").classList.remove("hidden");
};

window.openRecycleModal = function (batchId, code, weight) {
  $("#actionModalTitle").textContent = `Record Recycling Outcome (${code})`;
  $("#actionModalForm").innerHTML = `
    <div class="form-group">
      <label>Recovery Method</label>
      <select name="recovery_method">
        <option value="Hydrometallurgical">Hydrometallurgical</option>
        <option value="Pyrometallurgical">Pyrometallurgical</option>
        <option value="Direct Recycling">Direct Recycling</option>
      </select>
    </div>
    <div class="form-group">
      <label>Material Recovered (kg)</label>
      <input type="number" step="0.1" name="material_recovered_kg" value="${(weight * 0.85).toFixed(1)}" required />
    </div>
    <div class="form-group span-2">
      <label>Outcome Summary</label>
      <input type="text" name="outcome" value="Lithium, Cobalt & Nickel salts recovered safely" required />
    </div>
    <div class="span-2">
      <button type="submit" class="btn btn-primary full-width">Complete Recycling &amp; Issue Certificate</button>
    </div>
  `;
  $("#actionModalForm").onsubmit = async (e) => {
    e.preventDefault();
    const payload = { status: "RECYCLED", ...Object.fromEntries(new FormData(e.target)) };
    try {
      await api(`/api/batches/${batchId}/status`, { method: "PATCH", body: JSON.stringify(payload) });
      $("#actionModal").classList.add("hidden");
      toast(`${code} marked RECYCLED`);
      refreshAll();
    } catch (err) {
      toast(err.message, true);
    }
  };
  $("#actionModal").classList.remove("hidden");
};

window.changeUserRole = async function (userId, role) {
  try {
    await api(`/api/users/${userId}`, { method: "PATCH", body: JSON.stringify({ role }) });
    toast("User role updated");
    refreshAll();
  } catch (e) {
    toast(e.message, true);
  }
};

window.updatePointStatus = async function (pointId, status) {
  try {
    await api(`/api/points/${pointId}`, { method: "PATCH", body: JSON.stringify({ status }) });
    toast(`Facility status set to ${status}`);
    refreshAll();
  } catch (e) {
    toast(e.message, true);
  }
};

// ---------------- DATA REFRESH ----------------
async function refreshAll() {
  try {
    const [pts, bats, ships, dash] = await Promise.all([
      api("/api/points"),
      api("/api/batches"),
      api("/api/shipments"),
      api("/api/dashboard"),
    ]);
    state.points = pts.points;
    state.batches = bats.batches;
    state.shipments = ships.shipments;
    state.dashboard = dash;

    if (state.token) {
      const reqRes = await api("/api/requests").catch(() => ({ requests: [] }));
      state.requests = reqRes.requests;
    } else {
      state.requests = [];
    }

    populatePointSelects();
    renderOverview();
    renderMapLayers();
    renderCitizen();
    renderStaff();
    renderRecycler();
    renderAdmin();
  } catch (err) {
    toast(err.message, true);
  }
}

// ---------------- LIVE MONITORING ----------------
let _sseSource = null;

function startLiveStream() {
  if (_sseSource) _sseSource.close();
  _sseSource = new EventSource("/api/stream");
  const pill = $("#liveStreamBadge");

  _sseSource.addEventListener("update", (e) => {
    try {
      const data = JSON.parse(e.data);
      state.liveData = data;
      state.dataVersion = data.metrics?.data_version || state.dataVersion;
      renderLiveMonitor();
      renderMapLayers();
      if (pill) { pill.className = "live-pill"; pill.innerHTML = '<span class="live-dot"></span> LIVE'; }
    } catch (_) {}
  });

  _sseSource.addEventListener("ping", (e) => {
    try {
      const d = JSON.parse(e.data);
      const meta = $("#monitorSyncMeta");
      if (meta) meta.textContent = `Last ping: ${d.server_time} \u2022 version ${d.data_version}`;
      if (pill) { pill.className = "live-pill"; pill.innerHTML = '<span class="live-dot"></span> LIVE'; }
    } catch (_) {}
  });

  _sseSource.onerror = () => {
    if (pill) { pill.className = "live-pill offline"; pill.innerHTML = '<span class="live-dot"></span> OFFLINE'; }
    setTimeout(startLiveStream, 5000);
  };
}

function safetyClass(status) {
  return status === "CRITICAL" ? "critical" : status === "WARM" ? "warm" : "";
}

function renderLiveMonitor() {
  const d = state.liveData;
  if (!d) return;
  const m = d.metrics;

  $("#monitorKpiGrid").innerHTML = [
    ["Avg Bin Temp", `${m.avg_temp_c}\u00b0C`, "Across all monitored hubs"],
    ["Critical Hubs", m.critical_hubs, "Thermal or gas hazard active"],
    ["Active Shipments", m.active_shipments, "In transit right now"],
    ["Total Readings", m.total_readings, "Sensor records ingested"],
    ["Pending Requests", m.pending_requests, "Awaiting staff action"],
  ].map(([l, v, s]) => `<div class="kpi-card"><div class="kpi-label">${l}</div><div class="kpi-value">${v}</div><div class="kpi-sub">${s}</div></div>`).join("");

  if (m) {
    const meta = $("#monitorSyncMeta");
    if (meta) meta.textContent = `Streaming live via SSE \u2022 Last update: ${m.server_time} \u2022 DB version ${m.data_version}`;
  }

  $("#hubTelemetryGrid").innerHTML = (d.hubs || []).map((h) => {
    const fill = h.fill_pct ?? 0;
    const fillColor = fill >= 85 ? "var(--danger)" : fill >= 65 ? "var(--warn)" : "var(--primary)";
    const temp = h.temperature_c ?? "\u2014";
    const hum = h.humidity_pct ?? "\u2014";
    const gas = h.gas_ppm ?? "\u2014";
    const cls = safetyClass(h.safety_status);
    return `
      <div class="hub-card ${cls}">
        <div class="hub-card-head">
          <div>
            <strong style="font-size:0.88rem">${h.name}</strong>
            <div class="muted small">${h.point_type === "collection_centre" ? "Collection Centre" : "Authorized Recycler"}</div>
          </div>
          <div style="display:flex;gap:0.3rem">${badge(h.safety_status || "NORMAL")} ${badge(h.status)}</div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:var(--muted);margin-bottom:3px">
            <span>Fill Level</span><strong style="color:var(--text)">${h.current_load_kg}/${h.capacity_kg} kg (${fill}%)</strong>
          </div>
          <div style="height:7px;background:var(--surface);border-radius:999px;overflow:hidden;border:1px solid var(--border)">
            <div style="height:100%;width:${Math.min(fill,100)}%;background:${fillColor};border-radius:999px;transition:width 0.6s"></div>
          </div>
        </div>
        <div class="hub-metrics">
          <div><span>Temp</span><strong>${temp}\u00b0C</strong></div>
          <div><span>Humidity</span><strong>${hum}%</strong></div>
          <div><span>Gas</span><strong>${gas} ppm</strong></div>
        </div>
        <div class="muted small" style="text-align:right">${h.source_tag || "No sensor"} \u2022 ${h.last_reading_at ? h.last_reading_at.slice(11,19) : "\u2014"}</div>
      </div>`;
  }).join("") || `<div class="muted">No hubs found</div>`;

  $("#liveAlertsBox").innerHTML = (d.live_alerts || []).length
    ? d.live_alerts.map((a) => `<div class="alert-box ${a.level}"><strong>${a.title}</strong><div class="small">${a.detail}</div></div>`).join("")
    : `<div class="muted small">No active alerts. All hubs within safe parameters.</div>`;

  const FEED_ICONS = { BATCH: "\uD83D\uDCE6", REQUEST: "\uD83D\uDCCB", TELEMETRY: "\uD83D\uDCE1" };
  $("#liveActivityFeed").innerHTML = (d.activity_feed || []).map((ev) => `
    <div class="feed-item">
      <div class="feed-head">
        <span>${FEED_ICONS[ev.kind] || "\u2022"} <strong>${ev.title}</strong></span>
        ${badge(ev.kind)}
        <span class="muted small" style="white-space:nowrap">${ev.ts.slice(11,19)}</span>
      </div>
      <div class="muted small">${ev.detail}</div>
    </div>`).join("") || `<div class="muted small">No recent activity</div>`;

  $("#telemetryLogBody").innerHTML = (d.recent_readings || []).map((r) => `
    <tr>
      <td>${r.recorded_at.slice(11,19)}</td>
      <td>${r.point_name}</td>
      <td>${r.load_kg}</td>
      <td>${r.temperature_c}\u00b0C</td>
      <td>${r.humidity_pct}%</td>
      <td>${r.gas_ppm}</td>
      <td>${badge(r.safety_status)}</td>
      <td class="muted small">${r.source_tag}</td>
    </tr>`).join("") || `<tr><td colspan="8" class="muted">No telemetry readings yet</td></tr>`;
}

// ---------------- INIT ----------------
document.addEventListener("DOMContentLoaded", () => {
  initAuthEvents();
  updateAuthUI();

  $$(".tab-btn").forEach((b) => (b.onclick = () => switchTab(b.dataset.tab)));
  $("#closeActionBtn").onclick = () => $("#actionModal").classList.add("hidden");
  $$(".modal").forEach((m) =>
    m.addEventListener("click", (e) => {
      if (e.target === m) m.classList.add("hidden");
    })
  );
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") $$(".modal").forEach((m) => m.classList.add("hidden"));
  });

  $("#batchStatusFilter").onchange = renderOverview;
  $("#gisStatusFilter").onchange = renderMapLayers;
  $$(".gis-layer").forEach((cb) => (cb.onchange = renderMapLayers));

  $("#traceSearchBtn").onclick = () => {
    const code = $("#traceSearchInput").value.trim();
    if (code) traceBatch(code);
  };
  $("#traceSearchInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      $("#traceSearchBtn").click();
    }
  });

  $("#jumpToGisBtn").onclick = () => switchTab("gis");
  $("#printReportBtn").onclick = () => window.print();
  $("#planRouteBtn").onclick = planOptimalPickupRoute;
  $("#pickOnMapBtn").onclick = () => {
    state.pickingCoords = true;
    switchTab("gis");
    toast("Click anywhere on the GIS map to pick facility coordinates");
  };

  $("#locateMeBtn").onclick = () => {
    if (!navigator.geolocation) return findNearestPoints(18.5204, 73.8567);
    navigator.geolocation.getCurrentPosition(
      (pos) => findNearestPoints(pos.coords.latitude, pos.coords.longitude),
      () => {
        toast("Using Pune city centre as fallback location");
        findNearestPoints(18.5204, 73.8567);
      }
    );
  };

  $("#linkRequestSelect").onchange = (e) => {
    const rid = Number(e.target.value);
    const r = state.requests.find((x) => x.request_id === rid);
    if (!r) return;
    $("#batchPointSelect").value = r.point_id;
    $("#batchTypeInput").value = r.battery_type;
    $("#batchCondInput").value = r.condition;
    $("#batchQtyInput").value = r.quantity;
    $("#batchWtInput").value = r.weight_kg;
  };

  $("#citizenRequestForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.user) return $("#authModal").classList.remove("hidden");
    const payload = Object.fromEntries(new FormData(e.target));
    try {
      await api("/api/requests", { method: "POST", body: JSON.stringify(payload) });
      e.target.reset();
      toast("Collection request submitted!");
      refreshAll();
    } catch (err) {
      toast(err.message, true);
    }
  };

  $("#createBatchForm").onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target));
    if (!payload.request_id) delete payload.request_id;
    try {
      const res = await api("/api/batches", { method: "POST", body: JSON.stringify(payload) });
      e.target.reset();
      toast(`Batch ${res.batch.batch_code} created!`);
      refreshAll();
    } catch (err) {
      toast(err.message, true);
    }
  };

  $("#addPointForm").onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target));
    try {
      await api("/api/points", { method: "POST", body: JSON.stringify(payload) });
      e.target.reset();
      toast("Facility registered on GIS network!");
      refreshAll();
    } catch (err) {
      toast(err.message, true);
    }
  };

  refreshAll().then(() => {
    if (state.batches.length) traceBatch(state.batches[0].batch_code);
  });

  // ---- SSE LIVE STREAM ----
  startLiveStream();

  // ---- MONITOR TAB ----
  $("#refreshMonitorBtn").onclick = async () => {
    try {
      const d = await api("/api/monitor/live");
      state.liveData = d;
      renderLiveMonitor();
      toast("Monitor synced");
    } catch (e) { toast(e.message, true); }
  };

  // Load initial live snapshot for monitor tab
  api("/api/monitor/live").then((d) => { state.liveData = d; renderLiveMonitor(); }).catch(() => {});

  // ---- TELEMETRY FORM ----
  $("#telemetryForm").onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target));
    // Convert numeric fields
    payload.point_id = parseInt(payload.point_id);
    payload.temperature_c = parseFloat(payload.temperature_c);
    payload.humidity_pct = parseFloat(payload.humidity_pct);
    payload.gas_ppm = parseInt(payload.gas_ppm);
    if (payload.load_kg !== "") payload.load_kg = parseFloat(payload.load_kg);
    else delete payload.load_kg;
    try {
      const res = await api("/api/telemetry", { method: "POST", body: JSON.stringify(payload) });
      toast(`Reading ingested — Safety: ${res.reading.safety_status}`);
      // Stream will auto-push update; also refresh points
      await refreshAll();
    } catch (err) { toast(err.message, true); }
  };
});
