/* ============================================================
   TakeCare — logique frontend (JavaScript, sans framework)
   Communique avec l'API REST du backend Flask :
     GET/POST/PUT/DELETE  /api/brands, /api/models, /api/vehicles
     POST /api/search
     GET/POST/PUT/DELETE  /api/inspections (+ items, photos, report)
     GET /api/health, /api/stats, /api/catalog
   ============================================================ */

"use strict";

// Le frontend est servi par Flask (http://localhost:5000) : l'API est à la
// même origine. Si le fichier est ouvert directement, on cible localhost:5000.
const API_BASE = (location.protocol.startsWith("http")
  ? location.origin
  : "http://localhost:5000") + "/api";

// ---------------------------------------------------------------------------
// Outils génériques
// ---------------------------------------------------------------------------

function esc(s) {
  // Protection XSS : tout texte issu de la base est échappé avant affichage
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[c]);
}

let toastTimer = null;
function toast(message) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function api(path, options = {}) {
  const res = await fetch(API_BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Erreur API ${res.status}`);
  return data;
}

const STATUS_LABELS = {
  conforme: { label: "✓ Conforme", css: "ok" },
  a_surveiller: { label: "⚑ À surveiller", css: "warn" },
  probleme: { label: "✗ Problème détecté", css: "bad" },
  non_verifie: { label: "○ Non vérifié", css: "na" },
  non_applicable: { label: "– Non applicable", css: "na" },
};

const SEVERITY_BADGES = {
  "faible": "ok", "moyen": "warn", "élevé": "bad",
};

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------

let currentInspectionId = null;

function showView(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.getElementById(`view-${name}`).classList.add("active");
  document.querySelectorAll(".navbtn").forEach(b =>
    b.classList.toggle("active", b.dataset.view === name));
  window.scrollTo(0, 0);
  if (name === "dashboard") loadStats();
  if (name === "database") renderDatabase();
  if (name === "inspections") loadInspections();
}

document.querySelectorAll(".navbtn").forEach(btn =>
  btn.addEventListener("click", () => showView(btn.dataset.view)));

// ---------------------------------------------------------------------------
// Tableau de bord
// ---------------------------------------------------------------------------

async function loadStats() {
  try {
    const s = await api("/stats");
    document.getElementById("stat-inspections").textContent = s.inspections;
    document.getElementById("stat-terminées").textContent = s.inspections_terminees;
    document.getElementById("stat-vehicules").textContent = s.vehicules_conus;
    document.getElementById("stat-problemes").textContent = s.problemes_detectes;
  } catch (e) {
    toast("Backend injoignable : lancez `python backend/app.py` puis rechargez.");
  }
}

// ---------------------------------------------------------------------------
// Recherche d'annonce → checklist
// ---------------------------------------------------------------------------

let catalog = [];
let lastSearch = null;

async function loadCatalog() {
  catalog = await api("/catalog");
  const brandSel = document.getElementById("f-brand");
  brandSel.innerHTML = '<option value="">— Choisir une marque —</option>' +
    catalog.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join("");
}

function brandById(id) { return catalog.find(b => String(b.id) === String(id)); }
function modelById(brand, id) { return brand.models.find(m => String(m.id) === String(id)); }

function onBrandChange() {
  const brand = brandById(document.getElementById("f-brand").value);
  const modelSel = document.getElementById("f-model");
  const vehSel = document.getElementById("f-vehicle");
  modelSel.innerHTML = '<option value="">— Choisir un modèle —</option>';
  vehSel.innerHTML = '<option value="">— Détection automatique —</option>';
  if (!brand) return;
  modelSel.innerHTML += brand.models.map(m => {
    const years = m.year_start ? ` (${m.year_start}–${m.year_end ?? "?"})` : "";
    return `<option value="${m.id}">${esc(m.name)}${esc(years)}</option>`;
  }).join("");
}

function onModelChange() {
  const brand = brandById(document.getElementById("f-brand").value);
  const model = brand && modelById(brand, document.getElementById("f-model").value);
  const vehSel = document.getElementById("f-vehicle");
  vehSel.innerHTML = '<option value="">— Détection automatique —</option>';
  if (!model) return;
  vehSel.innerHTML += model.vehicles.map(v =>
    `<option value="${v.id}">${esc(v.engine_name)}${v.gearbox ? " — " + esc(v.gearbox) : ""}</option>`
  ).join("");
}

document.getElementById("f-brand").addEventListener("change", onBrandChange);
document.getElementById("f-model").addEventListener("change", onModelChange);

document.getElementById("search-form").addEventListener("submit", async ev => {
  ev.preventDefault();
  const box = document.getElementById("search-result");
  const vehicleId = document.getElementById("f-vehicle").value;
  const payload = {
    brand_name: brandById(document.getElementById("f-brand").value)?.name || "",
    model_name: modelById(brandById(document.getElementById("f-brand").value),
      document.getElementById("f-model").value)?.name || "",
    engine_name: document.getElementById("f-engine").value.trim(),
    fuel: document.getElementById("f-fuel").value,
    gearbox: document.getElementById("f-gearbox").value,
    year: document.getElementById("f-year").value,
    mileage_km: document.getElementById("f-mileage").value,
    price_eur: document.getElementById("f-price").value,
  };
  box.innerHTML = '<p class="muted">Recherche dans la base…</p>';
  try {
    lastSearch = await api("/search", { method: "POST", body: JSON.stringify(payload) });
    renderSearchResult();
  } catch (e) {
    box.innerHTML = `<p class="badge bad">${esc(e.message)}</p>`;
  }
});

function renderSearchResult() {
  const r = lastSearch;
  const box = document.getElementById("search-result");
  if (r.match === "exact") {
    // Correspondance exacte dans la base : checklist personnalisée
    box.innerHTML = `<div class="match-banner match-exact">✓ Correspondance exacte dans la base : ${esc(r.vehicle.brand_name)} ${esc(r.vehicle.model_name)} ${esc(r.vehicle.engine_name)}${r.vehicle.gearbox ? " (" + esc(r.vehicle.gearbox) + ")" : ""}. Checklist personnalisée : ${r.checklist.length} points de contrôle, dont les problèmes connus du modèle.</div>` + createBtn();
    return;
  }
  if (vehicleIdSelected()) {
    // Variante choisie explicitement : création directe
    box.innerHTML = `<div class="match-banner match-exact">Variante sélectionnée : ${esc(r.vehicle.brand_name)} ${esc(r.vehicle.model_name)} ${esc(r.vehicle.engine_name || "")}</div>` + createBtn();
    return;
  }
  const banners = {
    exact: `<div class="match-banner match-exact">✓ Correspondance exacte trouvée dans la base : ${esc(r.vehicle.brand_name)} ${esc(r.vehicle.model_name)} ${esc(r.vehicle.engine_name)} (${esc(r.vehicle.gearbox || "boîte ?")}). Checklist personnalisée avec ${r.checklist.length} points de contrôle.</div>`,
    close: `<div class="match-banner match-close">Correspondance proche trouvée (${esc(r.vehicle?.engine_name || "—")}). Vérifiez la variante ; la checklist contient les points généraux.</div>`,
    none: `<div class="match-banner match-none">Aucune variante exacte dans la base pour cette annonce. ${esc(r.message || "")}</div>`,
  };
  box.innerHTML = banners[r.match]
    + (r.alternatives ? `<p class="muted">Variantes proches : ${r.alternatives.map(v => esc(v.engine_name)).join(", ")}</p>` : "")
    + createBtn();
}

function vehicleIdSelected() {
  return Boolean(document.getElementById("f-vehicle").value) || (lastSearch && lastSearch.match === "exact");
}

function createBtn() {
  return `<button class="btn primary" onclick="createInspection()">➕ Créer l'inspection</button>`;
}

async function createInspection() {
  const f = id => document.getElementById(id).value;
  let payload;
  if (vehicleIdSelected() && lastSearch?.vehicle?.id) {
    payload = { vehicle_id: lastSearch.vehicle.id };
  } else {
    // Aucune variante exacte : création depuis les champs de l'annonce
    payload = lastSearchPayload() || {};
    if (!payload.brand_name) {
      toast("Renseignez au moins la marque et le modèle.");
      return;
    }
  }
  // Champs libres de l'annonce (kilométrage, prix, année…)
  payload.year = f("f-year");
  payload.mileage_km = f("f-mileage");
  payload.price_eur = f("f-price");
  payload.engine_name = f("f-engine");
  payload.fuel = f("f-fuel");
  payload.gearbox = f("f-gearbox");
  try {
    const insp = await api("/inspections", { method: "POST", body: JSON.stringify(payload) });
    toast(`Inspection n°${insp.id} créée : ${insp.total_items} points de contrôle.`);
    openInspection(insp.id);
  } catch (e) {
    toast(e.message);
  }
}

function lastSearchPayload() {
  // Recalcule le modèle choisi pour créer l'inspection sans variante exacte
  const brand = brandById(document.getElementById("f-brand").value);
  const model = brand && modelById(brand, document.getElementById("f-model").value);
  return { brand_name: brand?.name, model_name: model?.name };
}

// ---------------------------------------------------------------------------
// Base de données véhicules
// ---------------------------------------------------------------------------

async function renderDatabase() {
  const tree = document.getElementById("database-tree");
  try {
    catalog = await api("/catalog");
  } catch (e) {
    tree.innerHTML = `<p class="badge bad">Backend injoignable : ${esc(e.message)}</p>`;
    return;
  }
  tree.innerHTML = catalog.length ? catalog.map((b, i) => `
    <div class="brand-block ${i === 0 ? "open" : ""}">
      <div class="brand-head" onclick="this.parentElement.classList.toggle('open')">
        <span>${esc(b.name)}</span>
        <span class="muted">${b.models.length} modèle(s)</span>
      </div>
      <div class="brand-body">
        ${b.models.map(m => `
          <div class="model-row">
            <div class="model-title">${esc(m.name)} ${m.generation ? `<span class="muted">— ${esc(m.generation)}</span>` : ""}
              ${m.year_start ? `<span class="badge info">${m.year_start}–${m.year_end ?? "?"}</span>` : ""}</div>
            <div>
              ${m.vehicles.map(v => `
                <span class="vehicle-chip" data-vehicle="${v.id}" onclick="toggleIssues(${v.id}, this)">
                  ⚙ ${esc(v.engine_name)}${v.power_hp ? " · " + v.power_hp + " ch" : ""}${v.fuel ? " · " + esc(v.fuel) : ""}
                </span>`).join("") || '<span class="muted">Aucune motorisation enregistrée.</span>'}
            </div>
            <div class="issues-list" id="issues-${m.id}"></div>
          </div>`).join("")}
      </div>
    </div>`).join("") : '<p class="muted">Aucune marque en base. Lancez <code>python database/seed.py</code> dans backend/ pour charger les données de démonstration.</p>';
}

async function toggleIssues(vehicleId, chip) {
  const existing = chip.parentElement.parentElement.querySelector(".issue-item");
  const listDiv = chip.closest(".model-row").querySelector(".issues-list");
  if (existing && listDiv.dataset.vehicle === String(vehicleId)) { listDiv.innerHTML = ""; listDiv.dataset.vehicle = ""; return; }
  try {
    const issues = await api(`/vehicles/${vehicleId}/issues`);
    listDiv.dataset.vehicle = vehicleId;
    listDiv.innerHTML = issues.length ? issues.map(i => `
      <div class="issue-item sev-${esc(i.severity)}">
        <strong>${esc(i.name)}</strong>
        <span class="badge ${SEVERITY_BADGES[i.severity] || "na"}">${esc(i.severity)}</span>
        <span class="badge info">${esc(i.status === "defaut_documente" ? "documenté" : i.status === "defaut_possible" ? "signalé" : "vigilance")}</span>
        <p class="muted">${esc(i.description)}</p>
        ${i.symptoms ? `<p class="issue-meta"><b>Symptômes :</b> ${esc(i.symptoms)}</p>` : ""}
        ${i.check_points ? `<p class="issue-meta"><b>À vérifier :</b> ${esc(i.check_points)}</p>` : ""}
        ${i.consequences ? `<p class="issue-meta"><b>Conséquences :</b> ${esc(i.consequences)}</p>` : ""}
        ${i.repair_cost ? `<p class="issue-meta"><b>Coût estimatif :</b> ${esc(i.repair_cost)}</p>` : ""}
        ${i.frequency ? `<p class="issue-meta"><b>Fréquence :</b> ${esc(i.frequency)}</p>` : ""}
        ${i.source ? `<p class="issue-meta"><b>Source :</b> ${esc(i.source)}</p>` : ""}
        <button class="btn danger small no-print" style="margin-top:6px" onclick="deleteIssue(${i.id}, ${vehicleId})">Supprimer</button>
      </div>`).join("") : '<p class="muted">Aucun problème connu enregistré pour ce véhicule.</p>';
  } catch (e) { toast(e.message); }
}

async function deleteIssue(id, vehicleId) {
  if (!confirm("Supprimer ce problème connu ?")) return;
  await api(`/known-issues/${id}`, { method: "DELETE" });
  toast("Problème supprimé.");
  const chip = document.querySelector(`.vehicle-chip[data-vehicle="${vehicleId}"]`);
  if (chip) { chip.closest(".model-row").querySelector(".issues-list").dataset.vehicle = ""; toggleIssues(vehicleId, chip); }
}

function openIssueModal() {
  const sel = document.getElementById("i-vehicle");
  catalog = catalog.length ? catalog : [];
  sel.innerHTML = '<option value="">— Choisir un véhicule —</option>' + catalog.flatMap(b =>
    b.models.flatMap(m => m.vehicles.map(v =>
      `<option value="${v.id}">${esc(b.name)} ${esc(m.name)} — ${esc(v.engine_name)}</option>`))).join("");
  document.getElementById("modal-issue").classList.remove("hidden");
}

function closeModal(id) { document.getElementById(id).classList.add("hidden"); }

document.getElementById("issue-form").addEventListener("submit", async ev => {
  ev.preventDefault();
  const f = id => document.getElementById(id).value;
  try {
    await api("/known-issues", {
      method: "POST",
      body: JSON.stringify({
        vehicle_id: f("i-vehicle"), name: f("i-name"), category: f("i-category"),
        severity: f("i-severity"), status: f("i-status"), description: f("i-description"),
        symptoms: f("i-symptoms"), check_points: f("i-check"),
        consequences: f("i-consequences"), repair_cost: f("i-cost"), source: f("i-source"),
      }),
    });
    closeModal("modal-issue");
    toast("Problème connu ajouté à la base.");
    renderDatabase();
  } catch (e) { toast(e.message); }
});

// ---------------------------------------------------------------------------
// Liste des inspections
// ---------------------------------------------------------------------------

async function loadInspections() {
  const list = document.getElementById("inspections-list");
  try {
    const inspections = await api("/inspections");
    list.innerHTML = inspections.length ? inspections.map(i => {
      const done = i.total_items - i.counts.non_verifie - i.counts.non_applicable;
      const pct = i.total_items ? Math.round(100 * done / i.total_items) : 0;
      return `
      <div class="insp-card">
        <h4>${esc(i.brand_name)} ${esc(i.model_name)} ${i.year ? `<span class="muted">(${esc(i.year)})</span>` : ""}</h4>
        <div class="insp-sub">${esc(i.engine_name || "motorisation ?")} · ${i.mileage_km ? esc(i.mileage_km.toLocaleString("fr-FR")) + " km" : "km ?"} · ${i.price_eur ? esc(i.price_eur.toLocaleString("fr-FR")) + " €" : "prix ?"}</div>
        <div class="progress"><div style="width:${pct}%"></div></div>
        <div class="progress-text">${pct}% contrôlé · <span class="badge ok">${i.counts.conforme} ✓</span>
          <span class="badge warn">${i.counts.a_surveiller} ⚑</span>
          <span class="badge bad">${i.counts.probleme} ✗</span>
          <span class="badge ${i.status === "terminee" ? "ok" : "info"}">${i.status === "terminee" ? "Terminée" : "En cours"}</span></div>
        <div class="insp-actions">
          <button class="btn primary small" onclick="openInspection(${i.id})">Ouvrir</button>
          <button class="btn danger small" onclick="deleteInspection(${i.id})">Supprimer</button>
        </div>
      </div>`;
    }).join("") : '<p class="muted">Aucune inspection enregistrée pour le moment. Créez-en une depuis la recherche.</p>';
  } catch (e) {
    list.innerHTML = `<p class="badge bad">Backend injoignable : ${esc(e.message)}</p>`;
  }
}

async function deleteInspection(id) {
  if (!confirm("Supprimer cette inspection et tous ses points de contrôle ?")) return;
  await api(`/inspections/${id}`, { method: "DELETE" });
  toast("Inspection supprimée.");
  loadInspections();
}

// ---------------------------------------------------------------------------
// Détail d'inspection : checklist interactive + rapport
// ---------------------------------------------------------------------------

async function openInspection(id) {
  currentInspectionId = id;
  showView("inspection");
  const box = document.getElementById("inspection-detail");
  try {
    const insp = await api(`/inspections/${id}`);
    const done = insp.total_items - insp.counts.non_verifie - insp.counts.non_applicable;
    const pct = insp.total_items ? Math.round(100 * done / insp.total_items) : 0;

    const categories = [];
    insp.items.forEach(item => {
      let grp = categories.find(c => c.name === item.category);
      if (!grp) { grp = { name: item.category, items: [] }; categories.push(grp); }
      grp.items.push(item);
    });

    box.innerHTML = `
      <div class="card">
        <div class="insp-head">
          <div>
            <h2>📋 Inspection n°${insp.id}</h2>
            <p class="muted"><b>${esc(insp.brand_name)} ${esc(insp.model_name)}</b>
              ${insp.generation ? "· " + esc(insp.generation) : ""} ${insp.year ? "· " + esc(insp.year) : ""}<br>
              ${esc(insp.engine_name || "")} ${insp.power_hp ? "· " + insp.power_hp + " ch" : ""}
              · ${esc(insp.fuel || "carburant ?")} · ${esc(insp.gearbox || "boîte ?")}
              · ${insp.mileage_km ? esc(insp.mileage_km.toLocaleString("fr-FR")) + " km" : "kilométrage ?"}
              · ${insp.price_eur ? esc(insp.price_eur.toLocaleString("fr-FR")) + " €" : "prix ?"}</p>
          </div>
          <div class="no-print">
            <button class="btn" onclick="showView('inspections')">← Retour</button>
            <button class="btn primary" onclick="finishInspection()">Terminer & générer le bilan</button>
          </div>
        </div>
        <div class="progress"><div style="width:${pct}%"></div></div>
        <div class="progress-text">${pct}% des points contrôlés (${done}/${insp.total_items})
          <span class="badge ok">${insp.counts.conforme} conforme(s)</span>
          <span class="badge warn">${insp.counts.a_surveiller} à surveiller</span>
          <span class="badge bad">${insp.counts.probleme} problème(s)</span>
          <span class="badge na">${insp.counts.non_verifie} non vérifié(s)</span></div>
      </div>

      ${categories.map(grp => `
        <div class="card check-group-card">
          <div class="check-group">
            <h4>${esc(grp.name)} <span class="muted">${grp.items.length} point(s)</span></h4>
            ${grp.items.map(item => `
              <div class="check-item" data-item="${item.id}">
                <div class="label">${esc(item.label)}</div>
                <div class="help">${esc(item.help_text)}</div>
                <div class="status-buttons">
                  ${Object.entries(STATUS_LABELS).map(([key, meta]) => `
                    <button class="status-btn ${key} ${item.status === key ? "selected" : ""}"
                            onclick="setItemStatus(${item.id}, '${key}', this)">${meta.label}</button>`).join("")}
                </div>
                <input class="comment-input" placeholder="Commentaire (optionnel)…" value="${esc(item.comment || "")}"
                       onchange="setItemComment(${item.id}, this.value)">
                <div class="photos" id="photos-${item.id}">
                  ${item.photos.map(p => `<img src="${p.url}" class="photo-preview" alt="photo du contrôle">`).join("")}
                </div>
                <input type="file" accept="image/*" class="photo-file" id="photo-file-${item.id}" style="display:none"
                       onchange="uploadPhoto(${item.id}, this)">
                <button class="btn small ghost photo-btn no-print" onclick="document.getElementById('photo-file-${item.id}').click()">📷 Ajouter une photo</button>
              </div>`).join("")}
          </div>
        </div>`).join("")}

      <div id="report-zone"></div>`;
  } catch (e) {
    box.innerHTML = `<div class="card"><p class="badge bad">${esc(e.message)}</p></div>`;
  }
}

async function setItemStatus(itemId, status, btn) {
  const item = btn.closest(".check-item");
  item.querySelectorAll(".status-btn").forEach(b => b.classList.remove("selected"));
  btn.classList.add("selected");
  await api(`/inspections/${currentInspectionId}/items/${itemId}`,
            { method: "PUT", body: JSON.stringify({ status }) });
  refreshProgress();
}

async function setItemComment(itemId, comment) {
  await api(`/inspections/${currentInspectionId}/items/${itemId}`,
            { method: "PUT", body: JSON.stringify({ comment }) });
}

async function uploadPhoto(itemId, input) {
  if (!input.files.length) return;
  const form = new FormData();
  form.append("photo", input.files[0]);
  const res = await fetch(`${API_BASE}/inspections/${currentInspectionId}/items/${itemId}/photo`,
                          { method: "POST", body: form });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { toast(data.error || "Erreur d'envoi de la photo"); return; }
  document.getElementById(`photos-${itemId}`).innerHTML +=
    `<img src="${data.url}" class="photo-preview" alt="photo du contrôle">`;
  toast("Photo enregistrée.");
}

function refreshProgress() {
  // met à jour la barre de progression sans recharger toute la page
  const items = document.querySelectorAll(".check-item");
  let done = 0;
  items.forEach(it => {
    const sel = it.querySelector(".status-btn.selected");
    if (sel && !sel.classList.contains("non_verifie") && !sel.classList.contains("non_applicable")) done++;
  });
  const pct = items.length ? Math.round(100 * done / items.length) : 0;
  const bar = document.querySelector("#view-inspection .progress > div");
  const txt = document.querySelector("#view-inspection .progress-text");
  if (bar) bar.style.width = pct + "%";
  if (txt) txt.textContent = `${pct}% des points contrôlés (${done}/${items.length})`;
}

async function finishInspection() {
  await api(`/inspections/${currentInspectionId}`, {
    method: "PUT", body: JSON.stringify({ status: "terminee" }) });
  const r = await api(`/inspections/${currentInspectionId}/report`);
  const zone = document.getElementById("report-zone");
  const li = arr => arr.length
    ? `<ul class="report-list">${arr.map(x => `<li><b>${esc(x.category)}</b> : ${esc(x.label)}${x.comment ? ` — <i>${esc(x.comment)}</i>` : ""}</li>`).join("")}</ul>`
    : '<p class="muted">Aucun.</p>';
  zone.innerHTML = `
    <div class="card report-panel">
      <h3>🏁 Bilan de l'inspection</h3>
      <div class="indicator ${r.indicator}">${esc(r.indicator_label)}</div>
      <p class="muted" style="margin:10px 0">${esc(r.disclaimer)}</p>
      <p><span class="badge bad">${r.counts.probleme} problème(s) détecté(s)</span>
         <span class="badge warn">${r.counts.a_surveiller} point(s) à surveiller</span>
         <span class="badge na">${r.counts.non_verifie} point(s) non vérifié(s)</span></p>
      <h3>Problèmes détectés</h3>${li(r.problems)}
      <h3>Points à surveiller</h3>${li(r.watched)}
      <h3>Éléments non vérifiés</h3>${li(r.unverified)}
      <button class="btn primary no-print" onclick="window.print()">🖨 Imprimer / Exporter en PDF</button>
    </div>`;
  zone.scrollIntoView({ behavior: "smooth" });
  toast("Inspection terminée : bilan généré.");
}

// ---------------------------------------------------------------------------
// Initialisation
// ---------------------------------------------------------------------------

(async function init() {
  try {
    await loadCatalog();
  } catch (e) {
    toast("Backend injoignable : démarrez le serveur Flask puis rechargez la page.");
  }
  loadStats();
})();
