// LoreLab frontend (tier 1). Plain JavaScript, no framework. Every call goes to /api/..., which nginx forwards to
// the backend service (Docker Compose: "backend:5000", Kubernetes: the "backend" Service). The browser never talks
// to the database.
"use strict";

const API = "/api";

/** Escape text before putting it into HTML (stops script injection through world or character names). */
function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Form fields -> plain object of trimmed strings. */
function formData(form) {
  const out = {};
  for (const el of form.elements) if (el.name) out[el.name] = el.value.trim();
  return out;
}

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) throw new Error((data && data.error) || `Request failed (${res.status})`);
  return data;
}

function flash(message, kind = "success") {
  const area = document.getElementById("flash-area");
  if (!area) return;
  area.innerHTML = `<p class="flash ${kind === "error" ? "error" : "success"}" id="flash-message">${escapeHtml(message)}</p>`;
}

async function showApiStatus() {
  const el = document.getElementById("api-status");
  try {
    const h = await api("/health");
    el.textContent = `API ${h.status.toUpperCase()} · DATABASE ${h.database.toUpperCase()}`;
    el.dataset.state = "ok";
  } catch {
    el.textContent = "API UNREACHABLE";
    el.dataset.state = "down";
  }
}

// ---------- home page ----------
const SYMBOLS = ["✧", "♜", "☾"];

function worldCard(w) {
  return `<a class="world-card" href="/world.html?id=${Number(w.id)}" data-world-id="${Number(w.id)}">
    <div class="card-art art-${(w.id % 4) + 1}">
      <span class="card-symbol">${SYMBOLS[w.id % 3]}</span>
      <span class="card-genre">${escapeHtml(w.genre)}</span>
    </div>
    <div class="card-body">
      <h3>${escapeHtml(w.name)}</h3>
      <p>${escapeHtml(w.description)}</p>
      <div class="card-meta"><span>♙ ${Number(w.characters)} characters</span><span>Explore realm ↗</span></div>
    </div></a>`;
}

async function loadWorlds() {
  const gallery = document.getElementById("world-gallery");
  try {
    const worlds = await api("/worlds");
    document.getElementById("world-count").textContent = `${worlds.length} WORLDS`;
    gallery.innerHTML = worlds.length
      ? worlds.map(worldCard).join("")
      : `<div class="empty-card" id="empty-worlds"><span class="empty-star">✧</span><h3>Your atlas is waiting</h3>
         <p>Create your first fictional universe below. Give it a name, a mood, and a legend.</p></div>`;
  } catch (err) {
    gallery.innerHTML = `<div class="empty-card"><h3>The archive is out of reach</h3><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function setupHome() {
  loadWorlds();
  document.getElementById("world-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const data = formData(e.target);
    if (!data.name || !data.description) {
      flash("Please enter a world name and description.", "error");
      return;
    }
    try {
      const world = await api("/worlds", { method: "POST", body: JSON.stringify(data) });
      window.location.href = `/world.html?id=${Number(world.id)}&created=1`;
    } catch (err) {
      flash(err.message, "error");
    }
  });
}

// ---------- world page ----------
function entityCards(items, symbol, kicker, tags, empty) {
  if (!items.length) return `<div class="empty-card compact"><h3>${empty[0]}</h3><p>${empty[1]}</p></div>`;
  return items
    .map(
      (it) => `<article class="entity-card ${symbol.cls}">
      <div class="entity-symbol">${symbol.icon}</div><span class="entity-kicker">${escapeHtml(kicker(it))}</span>
      <h3 class="${symbol.cls}-name">${escapeHtml(it.name)}</h3><p>${escapeHtml(it.description)}</p>
      ${tags(it).length ? `<div class="entity-tags">${tags(it).map((t) => `<span>${escapeHtml(t)}</span>`).join("")}</div>` : ""}
    </article>`,
    )
    .join("");
}

function renderWorld(w) {
  document.title = `${w.name} | LoreLab`;
  document.getElementById("world-title").textContent = w.name;
  document.getElementById("world-genre").textContent = w.genre;
  document.getElementById("world-description").textContent = w.description;
  document.getElementById("world-stats").innerHTML =
    `<span>♙ ${w.characters.length} characters</span><span>⌖ ${w.locations.length} locations</span>` +
    `<span>✦ ${w.artifacts.length} artifacts</span>`;
  document.getElementById("character-count").textContent = `${w.characters.length} CHARACTERS`;
  document.getElementById("location-count").textContent = `${w.locations.length} LOCATIONS`;
  document.getElementById("artifact-count").textContent = `${w.artifacts.length} ARTIFACTS`;
  document.getElementById("character-list").innerHTML = entityCards(
    w.characters, { icon: "♙", cls: "character" }, (c) => c.role, (c) => [c.faction, `✧ ${c.ability}`],
    ["No characters yet", "Give your universe a hero, a villain, or a mysterious wanderer."],
  );
  document.getElementById("location-list").innerHTML = entityCards(
    w.locations, { icon: "⌖", cls: "location" }, (l) => l.kind, () => [],
    ["Uncharted territory", "Add a city, enchanted forest, forgotten ruin, or hidden realm."],
  );
  document.getElementById("artifact-list").innerHTML = entityCards(
    w.artifacts, { icon: "✦", cls: "artifact" }, () => "Ancient relic", (a) => [a.power],
    ["Legends are waiting", "Record a relic, enchanted weapon, or mysterious object."],
  );
}

const ADDED = { characters: "Character added to this universe.", locations: "Location added to your map.",
  artifacts: "Artifact added to the archive." };

function setupWorld() {
  const params = new URLSearchParams(window.location.search);
  const id = Number(params.get("id"));
  if (!Number.isInteger(id) || id <= 0) {
    document.getElementById("world-title").textContent = "World not found";
    return;
  }
  if (params.get("created")) flash("Your world has been created.");
  api(`/worlds/${id}`)
    .then(renderWorld)
    .catch((err) => {
      document.getElementById("world-title").textContent = "World not found";
      flash(err.message, "error");
    });
  for (const form of document.querySelectorAll("form[data-kind]")) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const kind = form.dataset.kind;
      try {
        const world = await api(`/worlds/${id}/${kind}`, { method: "POST", body: JSON.stringify(formData(form)) });
        renderWorld(world);
        form.reset();
        flash(ADDED[kind]);
        document.getElementById(kind).scrollIntoView({ block: "start" }); // show the new card
      } catch (err) {
        flash(err.message, "error");
      }
    });
  }
}

// run in the browser only (the unit tests load this file in Node)
if (typeof document !== "undefined") {
  showApiStatus();
  if (document.body.dataset.page === "home") setupHome();
  if (document.body.dataset.page === "world") setupWorld();
}
if (typeof module !== "undefined") module.exports = { escapeHtml, worldCard };
