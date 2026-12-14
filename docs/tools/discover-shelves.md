---
title: Discover Shelf Editor - PortMaster Wiki

# A tool for the PortMaster team, reached by its URL: not in the nav, not in search.
hide:
  - navigation
  - toc
search:
  exclude: true

# Everything here is drawn in the browser; nothing for glightbox to wrap.
glightbox: false
---

<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">

# Discover Shelf Editor

PortMaster's Discover screen shows the shelves listed in PortMaster-Info's
[`discover_shelves.json`](https://github.com/PortsMaster/PortMaster-Info/blob/main/discover_shelves.json).
Edit them here and see what Discover will show on any day, then copy or download the file and open a pull
request on PortMaster-Info with it. Nothing is saved anywhere but this browser.

<style>
.ds-bar { display: flex; flex-wrap: wrap; gap: 0.6rem 1rem; align-items: flex-end; padding: 0.8rem 1rem; }
.ds-bar .form-group { margin: 0; min-width: 9rem; }
.ds-bar .ds-status { flex: 1 1 16rem; font-size: 0.7rem; line-height: 1.5; opacity: 0.85; align-self: center; }
.ds-bar .ds-status.is-error { color: #e53935; opacity: 1; }
.ds-draft { margin: 0.8rem 0 0; padding: 0.5rem 0.8rem; border-radius: 8px; font-size: 0.7rem;
  background: rgba(255, 152, 0, 0.12); border: 1px solid rgba(255, 152, 0, 0.45);
  display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; justify-content: space-between; }
.ds-draft[hidden] { display: none; }

.ds-section-title { display: flex; align-items: baseline; justify-content: space-between; gap: 1rem;
  flex-wrap: wrap; margin: 1.6rem 0 0.6rem; }
.ds-section-title h2 { margin: 0 !important; }
.ds-section-title small { opacity: 0.7; font-size: 0.7rem; }

.ds-entry { border: 1px solid rgba(128, 128, 128, 0.3); border-radius: 10px; margin-bottom: 0.5rem; overflow: hidden; }
[data-md-color-scheme="light"] .ds-entry { background: #f4f4f4; }
[data-md-color-scheme="dark"] .ds-entry { background: #262626; }
.ds-entry-head { display: flex; align-items: center; gap: 0.6rem; padding: 0.45rem 0.6rem 0.45rem 0.8rem;
  cursor: pointer; user-select: none; }
.ds-entry-head:hover { background: rgba(128, 128, 128, 0.1); }
.ds-entry-num { font-size: 0.65rem; opacity: 0.55; min-width: 1.1rem; text-align: right; font-variant-numeric: tabular-nums; }
.ds-entry-title { font-weight: 600; font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ds-entry-title code { font-size: 0.65rem; font-weight: 400; opacity: 0.7; }
.ds-kind { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.05em; padding: 0.1rem 0.4rem;
  border-radius: 4px; border: 1px solid rgba(128, 128, 128, 0.45); opacity: 0.8; white-space: nowrap; }
.ds-pill { font-size: 0.65rem; padding: 0.1rem 0.45rem; border-radius: 999px; white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; max-width: 22rem; }
.ds-pill.is-ok { background: rgba(67, 160, 71, 0.18); color: #43a047; }
.ds-pill.is-off { background: rgba(128, 128, 128, 0.18); }
.ds-pill.is-warn { background: rgba(255, 152, 0, 0.18); color: #ef8f00; }
.ds-pill.is-error { background: rgba(229, 57, 53, 0.16); color: #e53935; }
.ds-entry-tools { margin-left: auto; display: flex; gap: 0.15rem; flex-shrink: 0; }
.ds-icon-btn { background: none; border: 0; color: inherit; opacity: 0.6; cursor: pointer; padding: 0.25rem 0.35rem;
  border-radius: 6px; font-size: 0.75rem; line-height: 1; }
.ds-icon-btn:hover:not(:disabled) { opacity: 1; background: rgba(128, 128, 128, 0.2); }
.ds-icon-btn:disabled { opacity: 0.2; cursor: default; }
.ds-icon-btn.is-danger:hover { color: #e53935; }
.ds-entry-body { padding: 0.4rem 1rem 0.9rem; border-top: 1px solid rgba(128, 128, 128, 0.2); }
.ds-entry:not(.open) .ds-entry-body { display: none; }

.ds-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0 1rem; }
.ds-sub { font-size: 0.7rem; font-weight: 600; margin: 0.9rem 0 0.4rem; opacity: 0.85; }
.ds-sub small { font-weight: 400; opacity: 0.8; }
.ds-rows { display: flex; flex-direction: column; gap: 0.35rem; }
.ds-row { display: flex; gap: 0.4rem; align-items: center; }
.ds-row > input, .ds-row > select { flex: 1 1 0; min-width: 0; }
.ds-row > .ds-narrow { flex: 0 0 5.5rem; }
.ds-row .ds-holds { font-size: 0.65rem; flex: 0 0 4.5rem; text-align: center; }
.ds-note { font-size: 0.65rem; opacity: 0.75; margin: 0.35rem 0 0; }
.ds-note.is-warn { color: #ef8f00; opacity: 1; }
.ds-portlist { counter-reset: dsport; }
.ds-portlist .ds-row { font-size: 0.72rem; padding: 0.15rem 0.3rem; border-radius: 6px; }
.ds-portlist .ds-row:hover { background: rgba(128, 128, 128, 0.12); }
.ds-portlist .ds-row::before { counter-increment: dsport; content: counter(dsport); min-width: 1.3rem;
  text-align: right; opacity: 0.5; font-variant-numeric: tabular-nums; }
.ds-portlist .ds-port-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ds-portlist .ds-port-name code { font-size: 0.6rem; opacity: 0.6; }
.ds-portlist .is-missing { color: #e53935; }
.ds-search { position: relative; margin-top: 0.4rem; }
.ds-suggest { position: absolute; z-index: 5; left: 0; right: 0; top: 100%; margin-top: 2px; border-radius: 8px;
  border: 1px solid rgba(128, 128, 128, 0.4); overflow: hidden; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25); }
[data-md-color-scheme="light"] .ds-suggest { background: #fff; }
[data-md-color-scheme="dark"] .ds-suggest { background: #303030; }
.ds-suggest button { display: block; width: 100%; text-align: left; background: none; border: 0; color: inherit;
  padding: 0.35rem 0.6rem; font-size: 0.72rem; cursor: pointer; }
.ds-suggest button:hover, .ds-suggest button.is-active { background: rgba(128, 128, 128, 0.2); }
.ds-suggest code { font-size: 0.6rem; opacity: 0.6; margin-left: 0.4rem; }

/* The Discover-like preview: dark, like the device, in either site theme. */
.ds-discover { background: #15161a; color: #eee; border-radius: 12px; padding: 0.9rem 0 0.6rem; }
.ds-shelf { margin-bottom: 0.9rem; }
.ds-shelf-head { padding: 0 1rem; display: flex; gap: 0.6rem; align-items: baseline; flex-wrap: wrap; }
.ds-shelf-head strong { font-size: 0.8rem; }
.ds-shelf-head span { font-size: 0.65rem; opacity: 0.6; }
.ds-shelf-head .ds-translated { font-size: 0.6rem; opacity: 0.5; font-style: italic; }
.ds-strip { display: flex; gap: 0.5rem; overflow-x: auto; padding: 0.45rem 1rem 0.35rem; scroll-snap-type: x proximity;
  scrollbar-width: thin; }
.ds-tile { display: block; flex: 0 0 8.5rem; width: 8.5rem; min-width: 0; scroll-snap-align: start; color: inherit !important; text-decoration: none; }
.ds-tile .ds-shot { display: block; position: relative; aspect-ratio: 4 / 3; border-radius: 6px; overflow: hidden; background: #2a2b31; }
.ds-tile .ds-shot img { position: absolute; inset: 0; width: 100% !important; height: 100% !important;
  max-width: none; object-fit: cover; display: block; }
.ds-tile .ds-rank { position: absolute; left: 0.25rem; top: 0.25rem; font-size: 0.55rem; font-weight: 700;
  background: rgba(0, 0, 0, 0.65); border-radius: 4px; padding: 0.05rem 0.3rem; line-height: 1.4; white-space: nowrap; }
.ds-tile .ds-rtr { position: absolute; right: 0.25rem; top: 0.25rem; font-size: 0.5rem; font-weight: 700;
  background: #43a047; color: #fff; border-radius: 4px; padding: 0.05rem 0.25rem; line-height: 1.4; white-space: nowrap; }
.ds-tile .ds-tile-title { display: block; font-size: 0.65rem; margin-top: 0.25rem; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }
.ds-tile small { display: block; font-size: 0.55rem; opacity: 0.55; white-space: nowrap; }
.ds-tile:hover .ds-shot { outline: 2px solid #ff9800; }
.ds-empty { padding: 0.5rem 1rem; font-size: 0.7rem; opacity: 0.6; }
.ds-hidden-list { margin: 0.4rem 1rem 0.2rem; font-size: 0.65rem; opacity: 0.7; line-height: 1.7; }
.ds-entry-body .ds-discover { margin-top: 0.9rem; padding-top: 0.6rem; }
.ds-entry-body .ds-shelf:last-child { margin-bottom: 0.2rem; }

.ds-stale #dsPreview, .ds-stale .ds-json textarea, .ds-stale [data-slot="preview"], .ds-stale [data-slot="pill"] {
  opacity: 0.55; transition: opacity 0.2s; }
.ds-json textarea { font-family: 'Roboto Mono', monospace; font-size: 0.68rem; line-height: 1.5; min-height: 22rem; }
.ds-warnings { font-size: 0.68rem; margin: 0.6rem 0 0; padding-left: 1.2rem; color: #ef8f00; }
.ds-warnings:empty { display: none; }

@media (max-width: 600px) {
  .ds-entry-head { flex-wrap: wrap; }
  .ds-pill { max-width: 100%; }
  .ds-tile { flex-basis: 7rem; width: 7rem; }
  .ds-row[data-cond] { flex-wrap: wrap; }
  .ds-row[data-cond] > select:first-child { flex: 1 1 100%; }
  .ds-row[data-cond] > input { flex: 1 1 6rem; }
}
</style>

<div class="porter-tool" id="dsTool">

<div class="porter-tool-panel ds-bar">
  <div class="form-group">
    <label for="dsDay">Show Discover on</label>
    <input type="date" id="dsDay" />
  </div>
  <div class="form-group">
    <label for="dsMode">Ready to Run (Y)</label>
    <select id="dsMode">
      <option value="all">All ports</option>
      <option value="rtr">Ready to Run only</option>
      <option value="files">Need game files</option>
    </select>
  </div>
  <div class="ds-status" id="dsStatus">Loading PortMaster-Info…</div>
  <div class="action-buttons" style="margin: 0">
    <button type="button" class="secondary-btn" id="dsOpen"><i class="bi bi-folder2-open"></i> Open file</button>
    <button type="button" class="secondary-btn" id="dsReload"><i class="bi bi-arrow-clockwise"></i> Start again from PortMaster-Info</button>
    <input type="file" id="dsFile" accept=".json,application/json" hidden />
  </div>
</div>

<div class="ds-draft" id="dsDraft" hidden>
  <span id="dsDraftText"></span>
  <button type="button" class="secondary-btn" id="dsDiscard">Discard my changes</button>
</div>

<div class="ds-section-title">
  <h2 id="shelves">Shelves</h2>
  <small>In order, top to bottom. Click a shelf to edit it.</small>
</div>

<div id="dsEntries"></div>

<div class="action-buttons">
  <button type="button" class="add-row-btn" data-add="ranked"><i class="bi bi-bar-chart"></i> Ranked shelf</button>
  <button type="button" class="add-row-btn" data-add="ports"><i class="bi bi-list-ol"></i> Hand-made shelf</button>
  <button type="button" class="add-row-btn" data-add="porter"><i class="bi bi-person"></i> Porter shelf</button>
  <button type="button" class="add-row-btn" data-add="genres"><i class="bi bi-tags"></i> Genre shelves</button>
</div>
<ul class="ds-warnings" id="dsWarnings"></ul>

<div class="ds-section-title">
  <h2 id="discover">Discover</h2>
  <small id="dsPreviewNote"></small>
</div>
<div class="ds-discover" id="dsPreview"><div class="ds-empty">Loading…</div></div>

<div class="ds-section-title">
  <h2 id="file">discover_shelves.json</h2>
  <small>Edit the text directly if you like, then Apply.</small>
</div>
<div class="ds-json">
  <textarea id="dsJson" spellcheck="false"></textarea>
  <p class="ds-note is-warn" id="dsJsonError" hidden></p>
  <div class="action-buttons">
    <button type="button" class="primary-btn" id="dsCopy"><i class="bi bi-clipboard"></i> Copy</button>
    <button type="button" class="secondary-btn" id="dsDownload"><i class="bi bi-download"></i> Download</button>
    <button type="button" class="secondary-btn" id="dsApply" disabled><i class="bi bi-check2"></i> Apply text</button>
  </div>
</div>

</div>

## How shelves work

Each shelf is one of four kinds. **Ranked** shelves list the ports a device can run, best first by one of
PortMaster-Info's download figures, keeping those that match every filter. **Porter** shelves do the same for one
porter's ports. **Genre shelves** are one entry that makes a ranked shelf for each genre listed, when the genre has
enough ranked ports. **Hand-made** shelves show the ports you pick, in your order (Port of the Month, seasons,
themes).

- **Filters** are PortMaster's port filters: a genre (`puzzle`), a porter in lower case, `rtr` (Ready to Run),
  `!rtr` (needs game files), or a runtime (`godot`, `mono`, `jre`, `solarus`, `rlvm`, `weston`, `mesa`).
- **Conditions** limit a shelf to some days. All of them must hold. Weekdays run from 1 (Monday) to 7 (Sunday).
  For `in`, list the values with commas: `6, 7` is the weekend.
- A device shows at most 20 ports on a shelf, and leaves out a shelf with fewer than 3 ports it can run. The
  preview here counts every port, so a device can show fewer.
- PortMaster shows its own translated name and description for the shelves it knows (`trending`, `potm`,
  `christmas`, `genre-puzzle` and so on), whatever the file says. Any other shelf shows the file's text.
- A shelf with a mistake is skipped (the others still publish), and is marked here in red.
- `port_trends.py` in PortMaster-Info makes the shelves from this file once a day. This page runs the same steps,
  and a test there checks they agree.

<script src="../../javascripts/discover-shelves.js"></script>
<script>
(function () {
  'use strict';

  const DS = window.DiscoverShelves;
  const INFO = 'https://raw.githubusercontent.com/PortsMaster/PortMaster-Info/refs/heads/main/';
  const REPOS = { main: 'PortsMaster/PortMaster-New', multiverse: 'PortsMaster-MV/PortMaster-MV-New' };
  const DRAFT_KEY = 'pm-discover-shelves-draft';

  const KINDS = {
    ranked: { label: 'Ranked', icon: 'bi-bar-chart' },
    porter: { label: 'Porter', icon: 'bi-person' },
    genres: { label: 'Genres', icon: 'bi-tags' },
    ports:  { label: 'Hand-made', icon: 'bi-list-ol' },
  };

  const FIELDS = {
    trend:   'Trending: last 7 days against the 4 weeks before',
    new:     'New & popular: downloads a day, ports added in the last 45 days',
    d7:      'Downloads in the last 7 days',
    d30:     'Downloads in the last 30 days',
    total:   'Downloads ever',
    added:   'Newest added first',
    updated: 'Newest updated first',
  };

  const VALUES = { 'date.year': 'Year', 'date.month': 'Month', 'date.day': 'Day of month', 'date.weekday': 'Weekday (1 Mon .. 7 Sun)' };

  // What PortMaster shows for the shelves it knows (hm_featured.discover_shelf_text), in English.
  const GUI_TEXT = {
    'trending': ['Trending', 'Top trending ports in the last 7 days.'],
    'new': ['New & Popular', 'The most downloaded new ports.'],
    'week': ['Popular This Week', 'The most downloaded ports in the last 7 days.'],
    'month': ['Top This Month', 'The most downloaded ports in the last 30 days.'],
    'rtr': ['Top Ready to Run', 'Popular ports that need no game files.'],
    'all-time': ['All-Time Top', 'The most downloaded ports ever.'],
    'added': ['Recently Added', 'The newest ports.'],
    'updated': ['Recently Updated', 'Ports with a new version.'],
    'potm': ['Port of the Month', "PortMaster's Port of the Month picks, newest first."],
    'halloween': ['Halloween', 'Spooky ports for Halloween.'],
    'christmas': ['Christmas', 'Festive ports for the holidays.'],
  };
  const GUI_GENRES = {
    'action': 'Action', 'adventure': 'Adventure', 'arcade': 'Arcade', 'casino/card': 'Casino/Card',
    'fps': 'First Person Shooter', 'platformer': 'Platformer', 'puzzle': 'Puzzle', 'racing': 'Racing',
    'rhythm': 'Rhythm', 'rpg': 'Role Playing Game', 'simulation': 'Simulation', 'sports': 'Sports',
    'strategy': 'Strategy', 'visual novel': 'Visual Novel',
  };

  function guiText(shelf) {
    const id = String(shelf.id);
    if (GUI_TEXT[id]) return GUI_TEXT[id];
    if (id.startsWith('genre-') && GUI_GENRES[id.slice(6)]) {
      const genre = GUI_GENRES[id.slice(6)];
      return [genre, `The most downloaded ${genre} ports.`];
    }
    return null;
  }

  const $ = id => document.getElementById(id);
  const els = {
    day: $('dsDay'), mode: $('dsMode'), status: $('dsStatus'), entries: $('dsEntries'), preview: $('dsPreview'),
    previewNote: $('dsPreviewNote'), warnings: $('dsWarnings'), json: $('dsJson'), jsonError: $('dsJsonError'),
    apply: $('dsApply'), draft: $('dsDraft'), draftText: $('dsDraftText'), file: $('dsFile'),
  };

  let portsJson = { ports: {} };
  let trends = { ports: {} };
  let data = { shelves: [] };
  let published = '';        // PortMaster-Info's file, as text, to tell when this differs
  let loaded = false;
  const openEntries = new WeakSet();
  let porterNames = [], genreNames = [], titleIndex = [];

  // ---- Helpers.

  function esc(text) {
    return String(text).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }

  function isDict(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function today() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  }

  function day() {
    return /^\d{4}-\d{2}-\d{2}$/.test(els.day.value) ? els.day.value : today();
  }

  function kindOf(entry) {
    if (!isDict(entry)) return null;
    if ('genres' in entry) return 'genres';
    if ('porter' in entry) return 'porter';
    if ('ports' in entry) return 'ports';
    return 'ranked';
  }

  function port(name) {
    return isDict(portsJson.ports) ? portsJson.ports[name] : undefined;
  }

  function portTitle(name) {
    const info = port(name);
    return info && info.attr && info.attr.title ? info.attr.title : name;
  }

  function screenshot(name) {
    const info = port(name);
    const shot = info && info.attr && info.attr.image && info.attr.image.screenshot;
    if (!shot) return '';
    const repo = REPOS[(info.source && info.source.repo) || 'main'] || REPOS.main;
    return `https://raw.githubusercontent.com/${repo}/refs/heads/main/ports/${encodeURIComponent(name.replace(/\.zip$/, ''))}/${encodeURIComponent(shot)}`;
  }

  function fileText() {
    return JSON.stringify(data, null, 4) + '\n';
  }

  function saveDraft() {
    try {
      if (fileText() === published) localStorage.removeItem(DRAFT_KEY);
      else localStorage.setItem(DRAFT_KEY, JSON.stringify({ saved: new Date().toISOString(), text: fileText() }));
    } catch (err) { /* private window: no draft */ }
    showDraftNote();
  }

  function showDraftNote() {
    const changed = loaded && fileText() !== published;
    els.draft.hidden = !changed;
    if (changed) {
      els.draftText.textContent = published
        ? 'Changed from PortMaster-Info\'s file. Your changes stay in this browser until you discard them.'
        : 'PortMaster-Info\'s file could not be loaded, so this is your own. It stays in this browser.';
    }
  }

  // ---- Loading.

  async function fetchJson(file) {
    const response = await fetch(INFO + file, { cache: 'no-cache' });
    if (!response.ok) throw new Error(`${file}: ${response.status}`);
    return response.text();
  }

  async function load() {
    const results = await Promise.allSettled(
      ['ports.json', 'port_trends.json', 'discover_shelves.json'].map(fetchJson));
    const problems = [];

    try { portsJson = JSON.parse(results[0].value); } catch (err) { problems.push('ports.json'); }
    try { trends = JSON.parse(results[1].value); } catch (err) { problems.push('port_trends.json'); }
    if (!isDict(portsJson) || !isDict(portsJson.ports)) portsJson = { ports: {} };
    if (!isDict(trends) || !isDict(trends.ports)) trends = { ports: {} };

    let infoShelves = null;
    try {
      infoShelves = JSON.parse(results[2].value);
      published = JSON.stringify(infoShelves, null, 4) + '\n';
    } catch (err) {
      problems.push('discover_shelves.json');
    }

    indexPorts();

    let draft = null;
    try { draft = JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null'); } catch (err) { draft = null; }
    if (draft && typeof draft.text === 'string' && draft.text !== published) {
      try { data = JSON.parse(draft.text); } catch (err) { data = infoShelves || { shelves: [] }; }
    } else {
      data = infoShelves || { shelves: [] };
    }
    if (!isDict(data) || !Array.isArray(data.shelves)) data = { shelves: [] };

    const count = Object.keys(portsJson.ports).length;
    els.status.classList.toggle('is-error', problems.length > 0);
    els.status.innerHTML = problems.length
      ? `Couldn't load ${problems.map(esc).join(', ')} from PortMaster-Info. ` +
        `${count ? `${count} ports loaded.` : 'The preview needs ports.json.'}`
      : `From PortMaster-Info: ${count} ports, download figures as of <strong>${esc(trends.as_of || '?')}</strong>.`;

    loaded = true;
    renderEntries();
    showDraftNote();
  }

  function indexPorts() {
    const porters = new Set(), genres = new Set();
    titleIndex = [];
    for (const [name, info] of Object.entries(portsJson.ports)) {
      const attr = isDict(info.attr) ? info.attr : {};
      (attr.porter || []).forEach(p => porters.add(String(p)));
      (attr.genres || []).forEach(g => genres.add(String(g)));
      titleIndex.push({ name, title: String(attr.title || name), key: `${attr.title || ''} ${name}`.toLowerCase() });
    }
    titleIndex.sort((a, b) => a.title.localeCompare(b.title));
    porterNames = [...porters].sort((a, b) => a.localeCompare(b));
    genreNames = [...genres].sort();

    let list = $('dsPorters');
    if (!list) {
      list = document.createElement('datalist');
      list.id = 'dsPorters';
      document.body.appendChild(list);
    }
    list.innerHTML = porterNames.map(p => `<option value="${esc(p)}"></option>`).join('');
  }

  // ---- Working out what the file makes.

  let state = null;

  function compute() {
    const values = DS.shelfValues(day());
    let result, fileError = null;
    try {
      result = DS.buildShelves(data, trends.ports, portsJson, day());
    } catch (err) {
      fileError = err.message;
      result = { shelves: [], warnings: [], entries: [] };
    }

    const entries = (Array.isArray(data.shelves) ? data.shelves : []).map((entry, index) => {
      const made = result.entries[index] || { shelves: [], error: null, warnings: [] };
      let holds = true;
      try { holds = DS.shelfRequired(isDict(entry) ? entry.requires : null, values); } catch (err) { holds = null; }
      return Object.assign({}, made, {
        holds,
        device: DS.deviceShelves(made.shelves, trends.ports, portsJson, els.mode.value),
      });
    });

    state = { fileError, warnings: result.warnings, entries };
  }

  // ---- Rendering: the shelves list.

  function entryLabel(entry) {
    if (!isDict(entry)) return `<em>${esc(JSON.stringify(entry))}</em>`;
    const kind = kindOf(entry);
    let title = typeof entry.name === 'string' && entry.name.trim() ? esc(entry.name)
      : kind === 'genres' ? `${Object.keys(isDict(entry.genres) ? entry.genres : {}).length} genres` : '<em>no name</em>';
    if (entry.id) title += ` <code>${esc(entry.id)}</code>`;
    return title;
  }

  function entryPill(index) {
    const info = state.entries[index];
    const entry = data.shelves[index];
    if (!info) return '';
    if (info.error) return `<span class="ds-pill is-error" title="${esc(info.error)}">Skipped: ${esc(info.error)}</span>`;
    if (info.holds === false) return `<span class="ds-pill is-off">Not on ${esc(day())}</span>`;

    const shown = info.device.filter(d => d.shown);
    let text, cls = 'is-ok';
    if (kindOf(entry) === 'genres') {
      text = `${shown.length} genre shelves`;
      if (!shown.length) cls = 'is-off';
    } else if (!info.device.length) {
      text = 'No ports'; cls = 'is-error';
    } else if (!shown.length) {
      text = `Hidden: ${info.device[0].reason}`; cls = 'is-off';
    } else {
      text = `${info.device[0].ports.length} ports`;
    }
    if (info.warnings.length) {
      cls = 'is-warn';
      text += `, ${info.warnings.length} unknown or repeated`;
    }
    return `<span class="ds-pill ${cls}">${esc(text)}</span>`;
  }

  function renderEntries() {
    cancelPending();
    compute();
    const shelves = Array.isArray(data.shelves) ? data.shelves : [];
    els.entries.innerHTML = shelves.map((entry, index) => {
      const kind = kindOf(entry);
      const open = isDict(entry) && openEntries.has(entry);
      return `<div class="ds-entry${open ? ' open' : ''}" data-index="${index}">
        <div class="ds-entry-head" data-act="toggle">
          <span class="ds-entry-num">${index + 1}</span>
          <i class="bi ${kind ? KINDS[kind].icon : 'bi-question-circle'}"></i>
          <span class="ds-entry-title">${entryLabel(entry)}</span>
          <span class="ds-kind">${kind ? KINDS[kind].label : 'Not a shelf'}</span>
          <span data-slot="pill">${entryPill(index)}</span>
          <span class="ds-entry-tools">
            <button type="button" class="ds-icon-btn" data-act="up" title="Move up" ${index === 0 ? 'disabled' : ''}><i class="bi bi-arrow-up"></i></button>
            <button type="button" class="ds-icon-btn" data-act="down" title="Move down" ${index === shelves.length - 1 ? 'disabled' : ''}><i class="bi bi-arrow-down"></i></button>
            <button type="button" class="ds-icon-btn" data-act="copy" title="Duplicate"><i class="bi bi-copy"></i></button>
            <button type="button" class="ds-icon-btn is-danger" data-act="delete" title="Delete"><i class="bi bi-trash3"></i></button>
          </span>
        </div>
        <div class="ds-entry-body">${open ? entryForm(entry, index) : ''}</div>
      </div>`;
    }).join('') || '<p class="ds-note">No shelves yet: add one below.</p>';

    renderOutputs(true);
  }

  // Everything but the open forms, after a keystroke.
  function renderOutputs(withJson) {
    if (!state) compute();
    els.entries.querySelectorAll('.ds-entry').forEach(card => {
      const index = Number(card.dataset.index);
      card.querySelector('[data-slot="pill"]').innerHTML = entryPill(index);
      card.querySelector('.ds-entry-title').innerHTML = entryLabel(data.shelves[index]);
      const slot = card.querySelector('[data-slot="preview"]');
      if (slot) slot.innerHTML = entryPreview(index);
    });

    els.warnings.innerHTML = [state.fileError].concat(state.warnings).filter(Boolean)
      .map(text => `<li>${esc(text)}</li>`).join('');
    renderPreview();
    if (withJson !== false) {
      els.json.value = fileText();
      els.apply.disabled = true;
      els.jsonError.hidden = true;
    }
  }

  function refresh() {
    cancelPending();
    compute();
    renderOutputs(true);
    saveDraft();
  }

  // Typing only changes the file; the shelves, previews and JSON catch up once typing stops for a few seconds
  // (or the box loses focus), since working them all out on every key makes the page lag.
  const TYPING_PAUSE = 4000;
  let pending = null;

  function cancelPending() {
    if (pending) clearTimeout(pending);
    pending = null;
    document.body.classList.remove('ds-stale');
  }

  function refreshSoon() {
    if (pending) clearTimeout(pending);
    pending = setTimeout(refresh, TYPING_PAUSE);
    document.body.classList.add('ds-stale');
  }

  function flushPending() {
    if (pending) refresh();
  }

  // ---- Rendering: one shelf's form.

  function option(value, label, selected) {
    return `<option value="${esc(value)}"${selected ? ' selected' : ''}>${esc(label)}</option>`;
  }

  function textField(key, label, value, help, attrs) {
    return `<div class="form-group">
      <label>${esc(label)}</label>
      <input type="text" data-key="${key}" value="${esc(value === undefined || value === null ? '' : value)}" ${attrs || ''} />
      ${help ? `<p class="help-text">${help}</p>` : ''}
    </div>`;
  }

  function fieldSelect(entry, kind) {
    const optional = kind === 'porter' || kind === 'genres';
    const current = entry.field;
    let html = optional ? option('', 'Downloads in the last 30 days (the default)', current === undefined) : '';
    for (const [value, label] of Object.entries(FIELDS)) {
      if (optional && value === 'd30') continue;
      html += option(value, label, current === value);
    }
    if (current !== undefined && !(current in FIELDS)) html += option(String(current), `${current} (not a field)`, true);
    return `<div class="form-group"><label>Rank by</label><select data-key="field">${html}</select>
      ${kind === 'genres' && (current === 'added' || current === 'updated')
        ? '<p class="help-text ds-note is-warn">Genre shelves only count ports with download figures, so a date field makes none.</p>' : ''}</div>`;
  }

  function filtersValue(entry) {
    return Array.isArray(entry.filters) ? entry.filters.join(', ') : (entry.filters === undefined ? '' : JSON.stringify(entry.filters));
  }

  function idHelp(entry) {
    return `Leave empty to make one from the name${entry.name ? ` (<code>${esc(DS.nameId(entry.name))}</code>)` : ''}.`;
  }

  function entryForm(entry, index) {
    if (!isDict(entry)) {
      return `<p class="ds-note is-warn">This entry isn't a shelf (it's not an object). Delete it, or fix it in the text below.</p>`;
    }
    const kind = kindOf(entry);
    let html = `<div class="ds-grid">
      <div class="form-group"><label>Kind</label><select data-act="kind">
        ${Object.entries(KINDS).map(([k, v]) => option(k, v.label, k === kind)).join('')}
      </select></div>
      ${textField('id', 'Id', entry.id, `<span data-slot="idhelp">${idHelp(entry)}</span>`)}`;

    if (kind !== 'genres') {
      html += textField('name', 'Name', entry.name) + textField('description', 'Description', entry.description);
    }
    if (kind === 'porter') {
      html += textField('porter', 'Porter', entry.porter, 'As in port.json, eg <code>Cebion</code>.', 'list="dsPorters"');
    }
    if (kind !== 'ports') html += fieldSelect(entry, kind);
    if (kind === 'genres') {
      html += `<div class="form-group"><label>Fewest ports</label>
        <input type="number" min="0" data-key="min_ports" value="${esc(entry.min_ports === undefined ? '' : entry.min_ports)}" placeholder="5" />
        <p class="help-text">A genre with fewer ranked ports gets no shelf.</p></div>`;
    }
    html += textField('filters', kind === 'genres' ? 'Extra filters' : 'Filters', filtersValue(entry),
      kind === 'ports' ? 'Only ports matching these are shown, in your order.' : 'Separate with commas: <code>rtr</code>, <code>!rtr</code>, a genre, a porter, a runtime.');
    html += '</div>';

    const gui = guiText({ id: entry.id || DS.nameId(entry.name) });
    if (gui && kind !== 'genres' && (gui[0] !== entry.name || gui[1] !== (entry.description || ''))) {
      html += `<p class="ds-note">PortMaster knows this id: it shows “${esc(gui[0])}: ${esc(gui[1])}” (translated), not the text here.</p>`;
    }

    if (kind === 'genres') html += genresForm(entry);
    if (kind === 'ports') html += portsForm(entry);
    html += requiresForm(entry);
    html += '<div data-slot="preview">' + entryPreview(index) + '</div>';
    return html;
  }

  function genresForm(entry) {
    const genres = isDict(entry.genres) ? entry.genres : {};
    const used = Object.keys(genres);
    const rows = used.map(genre => {
      const info = isDict(genres[genre]) ? genres[genre] : {};
      return `<div class="ds-row" data-genre="${esc(genre)}">
        <input type="text" class="ds-narrow" value="${esc(genre)}" disabled title="Genre" />
        <input type="text" data-gkey="name" value="${esc(info.name === undefined ? '' : info.name)}" placeholder="Name (default: ${esc(genre)})" />
        <input type="text" data-gkey="description" value="${esc(info.description === undefined ? '' : info.description)}" placeholder="Description" />
        <button type="button" class="ds-icon-btn" data-act="genre-up" title="Move up"><i class="bi bi-arrow-up"></i></button>
        <button type="button" class="ds-icon-btn is-danger" data-act="genre-delete" title="Remove"><i class="bi bi-x-lg"></i></button>
      </div>`;
    }).join('');
    const unused = genreNames.filter(g => !used.includes(g));
    return `<div class="ds-sub">Genres <small>(a shelf each, in this order)</small></div>
      <div class="ds-rows">${rows}</div>
      ${unused.length ? `<div class="ds-row" style="margin-top:0.4rem"><select data-act="genre-add">
        ${option('', 'Add a genre…', true)}${unused.map(g => option(g, g, false)).join('')}</select></div>` : ''}`;
  }

  function portsForm(entry) {
    const ports = Array.isArray(entry.ports) ? entry.ports : [];
    const seen = new Set();
    const rows = ports.map((name, i) => {
      const known = typeof name === 'string' && port(name);
      const repeated = seen.has(name);
      seen.add(name);
      const problem = !known ? 'not in ports.json' : repeated ? 'repeated' : '';
      return `<div class="ds-row" data-port="${i}">
        <span class="ds-port-name${problem ? ' is-missing' : ''}">${known ? esc(portTitle(name)) : ''} <code>${esc(typeof name === 'string' ? name : JSON.stringify(name))}</code>${problem ? ` (${problem})` : ''}</span>
        <button type="button" class="ds-icon-btn" data-act="port-up" title="Move up" ${i === 0 ? 'disabled' : ''}><i class="bi bi-arrow-up"></i></button>
        <button type="button" class="ds-icon-btn" data-act="port-down" title="Move down" ${i === ports.length - 1 ? 'disabled' : ''}><i class="bi bi-arrow-down"></i></button>
        <button type="button" class="ds-icon-btn is-danger" data-act="port-delete" title="Remove"><i class="bi bi-x-lg"></i></button>
      </div>`;
    }).join('');
    return `<div class="ds-sub">Ports <small>(${ports.length}, shown in this order)</small></div>
      <div class="ds-rows ds-portlist">${rows}</div>
      <div class="ds-search">
        <input type="text" data-act="port-search" placeholder="Add a port: type part of its title" autocomplete="off" />
        <div class="ds-suggest" hidden></div>
      </div>`;
  }

  function operandText(operand) {
    if (Array.isArray(operand)) return operand.join(', ');
    return operand === undefined || operand === null ? '' : String(operand);
  }

  function requiresForm(entry) {
    const requires = Array.isArray(entry.requires) ? entry.requires : [];
    const values = DS.shelfValues(day());
    const rows = requires.map((condition, i) => {
      if (!Array.isArray(condition) || condition.length !== 3) {
        return `<div class="ds-row" data-cond="${i}"><span class="ds-port-name is-missing">Not a condition: <code>${esc(JSON.stringify(condition))}</code></span>
          <button type="button" class="ds-icon-btn is-danger" data-act="cond-delete" title="Remove"><i class="bi bi-x-lg"></i></button></div>`;
      }
      const [name, operator, operand] = condition;
      let holds;
      try { holds = DS.shelfRequired([condition], values) ? 'yes' : 'no'; } catch (err) { holds = 'error'; }
      return `<div class="ds-row" data-cond="${i}">
        <select data-ckey="0">${Object.entries(VALUES).map(([v, l]) => option(v, l, v === name)).join('')}
          ${name in VALUES ? '' : option(String(name), `${name} (unknown)`, true)}</select>
        <select data-ckey="1" class="ds-narrow">${DS.OPERATORS.map(op => option(op, op, op === operator)).join('')}
          ${DS.OPERATORS.includes(operator) ? '' : option(String(operator), `${operator} (unknown)`, true)}</select>
        <input type="text" data-ckey="2" value="${esc(operandText(operand))}" placeholder="${operator === 'in' ? 'eg 6, 7' : 'eg 12'}" />
        <span class="ds-holds ds-pill ${holds === 'yes' ? 'is-ok' : holds === 'no' ? 'is-off' : 'is-error'}" title="On ${esc(day())}">${holds === 'yes' ? 'holds' : holds === 'no' ? "doesn't" : 'error'}</span>
        <button type="button" class="ds-icon-btn is-danger" data-act="cond-delete" title="Remove"><i class="bi bi-x-lg"></i></button>
      </div>`;
    }).join('');
    const odd = entry.requires !== undefined && entry.requires !== null && !Array.isArray(entry.requires);
    return `<div class="ds-sub">Only on days when <small>(all must hold; none: every day)</small></div>
      ${odd ? `<p class="ds-note is-warn">"requires" isn't a list: <code>${esc(JSON.stringify(entry.requires))}</code></p>` : ''}
      <div class="ds-rows">${rows}</div>
      <div class="action-buttons" style="margin-top:0.4rem">
        <button type="button" class="secondary-btn" data-act="cond-add"><i class="bi bi-plus-lg"></i> Condition</button>
        <button type="button" class="secondary-btn" data-act="cond-month"><i class="bi bi-calendar3"></i> A month</button>
        <button type="button" class="secondary-btn" data-act="cond-range"><i class="bi bi-calendar-range"></i> Days of a month</button>
      </div>`;
  }

  // ---- Rendering: shelves as Discover shows them.

  function figure(field, name) {
    if (field === 'added' || field === 'updated') {
      const info = port(name);
      return info && info.source ? (info.source[field === 'added' ? 'date_added' : 'date_updated'] || '') : '';
    }
    const value = isDict(trends.ports[name]) ? trends.ports[name][field] : undefined;
    if (value === undefined) return '';
    const n = Number(value).toLocaleString();
    return { trend: `trend ${n}`, new: `${n} a day`, d7: `${n} this week`, d30: `${n} this month`, total: `${n} in all` }[field] || n;
  }

  function shelfRow(device) {
    const shelf = device.shelf;
    const gui = guiText(shelf);
    const name = gui ? gui[0] : shelf.name;
    const description = gui ? gui[1] : shelf.description;
    const tiles = device.ports.map((name, i) => {
      const info = port(name);
      const shot = screenshot(name);
      const rtr = info && info.attr && info.attr.rtr;
      return `<a class="ds-tile" href="../../port/?name=${encodeURIComponent(name.replace(/\.zip$/, ''))}" target="_blank" rel="noopener">
        <span class="ds-shot">${shot ? `<img src="${esc(shot)}" alt="" loading="lazy" onerror="this.remove()">` : ''}
          <span class="ds-rank">${i + 1}</span>${rtr ? '<span class="ds-rtr">RTR</span>' : ''}</span>
        <span class="ds-tile-title">${esc(portTitle(name))}</span>
        <small>${esc(shelf.ports ? '' : figure(shelf.field, name))}</small>
      </a>`;
    }).join('');
    return `<div class="ds-shelf">
      <div class="ds-shelf-head"><strong>${esc(name)}</strong><span>${esc(description)}</span>
        ${gui ? '<span class="ds-translated">PortMaster\'s own text</span>' : ''}
        ${device.shown ? '' : `<span class="ds-translated">not shown: ${esc(device.reason)}</span>`}</div>
      <div class="ds-strip">${tiles || '<span class="ds-empty">No ports.</span>'}</div>
    </div>`;
  }

  function entryPreview(index) {
    const info = state && state.entries[index];
    if (!info || info.error || info.holds === false || !info.device.length) return '';
    return `<div class="ds-discover">${info.device.map(shelfRow).join('')}</div>`;
  }

  function renderPreview() {
    const modes = { all: 'all ports', rtr: 'Ready to Run only', files: 'ports that need game files' };
    els.previewNote.textContent = `On ${day()}, ${modes[els.mode.value]}, every device at once.`;

    const shown = [], hidden = [];
    state.entries.forEach((info, index) => {
      const entry = data.shelves[index];
      const label = isDict(entry) ? (entry.name || entry.id || `shelf ${index + 1}`) : `shelf ${index + 1}`;
      if (info.error) hidden.push(`${label}: skipped (${info.error})`);
      else if (info.holds === false) hidden.push(`${label}: not on this day`);
      info.device.forEach(device => {
        if (device.shown) shown.push(device);
        else hidden.push(`${device.shelf.name}: ${device.reason}`);
      });
    });

    els.preview.innerHTML = (shown.map(shelfRow).join('') || '<div class="ds-empty">No shelves on this day.</div>') +
      (hidden.length ? `<div class="ds-hidden-list"><strong>Not shown:</strong> ${hidden.map(esc).join(' · ')}</div>` : '');
  }

  // ---- Editing.

  function setKey(entry, key, value) {
    if (value === '' || value === undefined) delete entry[key];
    else entry[key] = value;
  }

  function parseFilters(text) {
    const list = text.split(',').map(s => s.trim()).filter(Boolean);
    return list.length ? list : undefined;
  }

  function parseOperand(text, operator) {
    const one = s => (/^-?\d+$/.test(s.trim()) ? parseInt(s, 10) : s.trim());
    if (operator === 'in') return text.split(',').map(s => s.trim()).filter(Boolean).map(one);
    return one(text);
  }

  function entryAt(element) {
    const card = element.closest('.ds-entry');
    return card ? { card, index: Number(card.dataset.index), entry: data.shelves[Number(card.dataset.index)] } : null;
  }

  function setKind(entry, kind) {
    ['genres', 'porter', 'ports', 'min_ports'].forEach(key => delete entry[key]);
    if (kind === 'ranked' && !entry.field) entry.field = 'd30';
    if (kind === 'porter') entry.porter = '';
    if (kind === 'ports') { entry.ports = []; delete entry.field; }
    if (kind === 'genres') entry.genres = {};
  }

  const NEW_ENTRIES = {
    ranked: () => ({ name: 'New shelf', description: '', field: 'd30' }),
    ports: () => ({ name: 'New shelf', description: '', ports: [] }),
    porter: () => ({ name: 'New porter shelf', description: '', porter: '' }),
    genres: () => ({ id: 'genres', field: 'd30', genres: {} }),
  };

  els.entries.addEventListener('input', event => {
    const target = event.target;
    const at = entryAt(target);
    if (!at || !isDict(at.entry)) return;
    const entry = at.entry;

    if (target.dataset.key) {
      const key = target.dataset.key;
      if (key === 'filters') setKey(entry, key, parseFilters(target.value));
      else if (key === 'min_ports') setKey(entry, key, target.value === '' ? undefined : Number(target.value));
      else if (key === 'porter') entry.porter = target.value;
      else setKey(entry, key, target.value);
      if (target.tagName === 'SELECT') {
        // The rank-by notes change with the field.
        refreshForm(at);
        refresh();
        return;
      }
      if (key === 'name') {
        const help = at.card.querySelector('[data-slot="idhelp"]');
        if (help) help.innerHTML = idHelp(entry);
      }
      refreshSoon();
    } else if (target.dataset.gkey) {
      const genre = target.closest('[data-genre]').dataset.genre;
      if (!isDict(entry.genres[genre])) entry.genres[genre] = {};
      setKey(entry.genres[genre], target.dataset.gkey, target.value);
      refreshSoon();
    } else if (target.dataset.ckey) {
      const i = Number(target.closest('[data-cond]').dataset.cond);
      const condition = entry.requires[i];
      const slot = Number(target.dataset.ckey);
      condition[slot] = slot === 2 ? parseOperand(target.value, condition[1]) : target.value;
      if (slot === 1) condition[2] = parseOperand(operandText(condition[2]), condition[1]);
      updateHolds(at.card, entry);
      if (target.tagName === 'SELECT') refresh(); else refreshSoon();
    } else if (target.dataset.act === 'port-search') {
      suggest(target);
    }
  });

  // select elements fire 'change' (Safari doesn't always fire 'input' for them).
  els.entries.addEventListener('change', event => {
    const target = event.target;
    const at = entryAt(target);
    if (!at || !isDict(at.entry)) return;
    if (target.tagName === 'SELECT' && (target.dataset.key || target.dataset.ckey)) {
      target.dispatchEvent(new Event('input', { bubbles: true }));
      if (target.dataset.ckey === '1') refreshForm(at);
      return;
    }
    if (target.dataset.act === 'kind') {
      setKind(at.entry, target.value);
      renderEntries();
      saveDraft();
    } else if (target.dataset.act === 'genre-add' && target.value) {
      at.entry.genres[target.value] = {};
      renderEntries();
      saveDraft();
    }
  });

  function refreshForm(at) {
    const body = at.card.querySelector('.ds-entry-body');
    const focused = document.activeElement;
    const key = focused && body.contains(focused) ? focused.dataset.key || focused.dataset.ckey : null;
    const condRow = focused && focused.closest('[data-cond]');
    const caret = focused && 'selectionStart' in focused ? focused.selectionStart : null;
    compute();
    body.innerHTML = entryForm(at.entry, at.index);
    if (key) {
      const selector = condRow ? `[data-cond="${condRow.dataset.cond}"] [data-ckey="${key}"]` : `[data-key="${key}"]`;
      const again = body.querySelector(selector);
      if (again) {
        again.focus();
        try { if (caret !== null) again.setSelectionRange(caret, caret); } catch (err) { /* not a text box */ }
      }
    }
  }

  function updateHolds(card, entry) {
    const values = DS.shelfValues(day());
    card.querySelectorAll('[data-cond]').forEach(row => {
      const pill = row.querySelector('.ds-holds');
      if (!pill) return;
      let holds;
      try { holds = DS.shelfRequired([entry.requires[Number(row.dataset.cond)]], values) ? 'yes' : 'no'; } catch (err) { holds = 'error'; }
      pill.className = `ds-holds ds-pill ${holds === 'yes' ? 'is-ok' : holds === 'no' ? 'is-off' : 'is-error'}`;
      pill.textContent = holds === 'yes' ? 'holds' : holds === 'no' ? "doesn't" : 'error';
    });
  }

  function move(list, from, to) {
    if (to < 0 || to >= list.length) return;
    const [item] = list.splice(from, 1);
    list.splice(to, 0, item);
  }

  els.entries.addEventListener('click', event => {
    const button = event.target.closest('[data-act]');
    if (button && button.tagName !== 'SELECT' && button.tagName !== 'INPUT') flushPending();
    if (!button || button.tagName === 'SELECT' || button.tagName === 'INPUT') return;
    const at = entryAt(button);
    if (!at) return;
    const act = button.dataset.act;
    const entry = at.entry;

    if (act === 'toggle') {
      if (event.target.closest('.ds-entry-tools')) return;
      if (!isDict(entry)) {
        at.card.classList.toggle('open');
        at.card.querySelector('.ds-entry-body').innerHTML = entryForm(entry, at.index);
        return;
      }
      if (openEntries.has(entry)) openEntries.delete(entry); else openEntries.add(entry);
      at.card.classList.toggle('open', openEntries.has(entry));
      at.card.querySelector('.ds-entry-body').innerHTML = openEntries.has(entry) ? entryForm(entry, at.index) : '';
      return;
    }

    if (act === 'up') move(data.shelves, at.index, at.index - 1);
    else if (act === 'down') move(data.shelves, at.index, at.index + 1);
    else if (act === 'copy') {
      const copy = JSON.parse(JSON.stringify(entry));
      if (isDict(copy)) {
        if (copy.id) copy.id = `${copy.id}-copy`;
        else if (typeof copy.name === 'string') copy.name = `${copy.name} (copy)`;
        openEntries.add(copy);
      }
      data.shelves.splice(at.index + 1, 0, copy);
    } else if (act === 'delete') {
      const label = isDict(entry) ? (entry.name || entry.id || 'this shelf') : 'this entry';
      if (!confirm(`Delete ${label}?`)) return;
      data.shelves.splice(at.index, 1);
    } else if (act === 'genre-up' || act === 'genre-delete') {
      const genre = button.closest('[data-genre]').dataset.genre;
      const keys = Object.keys(entry.genres);
      const i = keys.indexOf(genre);
      if (act === 'genre-delete') keys.splice(i, 1); else move(keys, i, i - 1);
      const old = entry.genres;
      entry.genres = {};
      keys.forEach(k => { entry.genres[k] = old[k]; });
    } else if (act.startsWith('port-')) {
      if (act === 'port-search') return;
      const i = Number(button.closest('[data-port]').dataset.port);
      if (act === 'port-delete') entry.ports.splice(i, 1);
      else move(entry.ports, i, act === 'port-up' ? i - 1 : i + 1);
    } else if (act === 'cond-add' || act === 'cond-month' || act === 'cond-range') {
      if (!Array.isArray(entry.requires)) entry.requires = [];
      const month = Number(day().slice(5, 7));
      if (act === 'cond-add') entry.requires.push(['date.weekday', 'in', [6, 7]]);
      if (act === 'cond-month') entry.requires.push(['date.month', '==', month]);
      if (act === 'cond-range') {
        entry.requires.push(['date.month', '==', month], ['date.day', '>=', 1], ['date.day', '<=', 7]);
      }
    } else if (act === 'cond-delete') {
      entry.requires.splice(Number(button.closest('[data-cond]').dataset.cond), 1);
      if (!entry.requires.length) delete entry.requires;
    } else if (act === 'suggest') {
      return;
    } else {
      return;
    }

    renderEntries();
    saveDraft();
  });

  // ---- Adding ports to a hand-made shelf by title.

  function suggest(input) {
    const box = input.parentElement.querySelector('.ds-suggest');
    const query = input.value.trim().toLowerCase();
    if (query.length < 2) { box.hidden = true; return; }
    const at = entryAt(input);
    const have = new Set(Array.isArray(at.entry.ports) ? at.entry.ports : []);
    const words = query.split(/\s+/);
    const found = titleIndex.filter(p => !have.has(p.name) && words.every(w => p.key.includes(w))).slice(0, 8);
    box.innerHTML = found.map((p, i) => `<button type="button" data-name="${esc(p.name)}" class="${i === 0 ? 'is-active' : ''}">${esc(p.title)}<code>${esc(p.name)}</code></button>`).join('')
      || '<button type="button" disabled>No port matches.</button>';
    box.hidden = false;
  }

  function addPort(input, name) {
    const at = entryAt(input);
    if (!name || !at) return;
    at.entry.ports.push(name);
    renderEntries();
    saveDraft();
    const again = els.entries.querySelector(`.ds-entry[data-index="${at.index}"] [data-act="port-search"]`);
    if (again) again.focus();
  }

  els.entries.addEventListener('mousedown', event => {
    const choice = event.target.closest('.ds-suggest button[data-name]');
    if (!choice) return;
    event.preventDefault();
    addPort(choice.closest('.ds-search').querySelector('input'), choice.dataset.name);
  });

  els.entries.addEventListener('keydown', event => {
    const input = event.target;
    if (input.dataset.act !== 'port-search') return;
    const box = input.parentElement.querySelector('.ds-suggest');
    const buttons = [...box.querySelectorAll('button[data-name]')];
    let active = buttons.findIndex(b => b.classList.contains('is-active'));
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (!buttons.length) return;
      active = (active + (event.key === 'ArrowDown' ? 1 : -1) + buttons.length) % buttons.length;
      buttons.forEach((b, i) => b.classList.toggle('is-active', i === active));
    } else if (event.key === 'Enter') {
      event.preventDefault();
      if (buttons[active]) addPort(input, buttons[active].dataset.name);
    } else if (event.key === 'Escape') {
      box.hidden = true;
    }
  });

  els.entries.addEventListener('focusout', event => {
    if (event.target.tagName === 'INPUT' && event.target.dataset.act !== 'port-search') {
      // Leaving a box: catch up now, unless focus moved to another box of the same form (then keep typing fast).
      setTimeout(() => {
        const now = document.activeElement;
        if (!(now && now.tagName === 'INPUT' && els.entries.contains(now))) flushPending();
      }, 0);
    }
    if (event.target.dataset && event.target.dataset.act === 'port-search') {
      const box = event.target.parentElement.querySelector('.ds-suggest');
      setTimeout(() => { box.hidden = true; }, 150);
    }
  });

  document.querySelectorAll('[data-add]').forEach(button => {
    button.addEventListener('click', () => {
      if (!Array.isArray(data.shelves)) data.shelves = [];
      const entry = NEW_ENTRIES[button.dataset.add]();
      openEntries.add(entry);
      data.shelves.push(entry);
      renderEntries();
      saveDraft();
      const card = els.entries.lastElementChild;
      if (card) {
        card.scrollIntoView({ block: 'center', behavior: 'smooth' });
        const name = card.querySelector('[data-key="name"]');
        if (name) { name.focus(); name.select(); }
      }
    });
  });

  // ---- The day, the Ready to Run choice, the file.

  els.day.value = today();
  els.day.addEventListener('change', renderEntries);
  els.mode.addEventListener('change', () => { flushPending(); compute(); renderOutputs(false); });

  els.json.addEventListener('focus', flushPending);
  els.json.addEventListener('input', () => {
    els.apply.disabled = els.json.value === fileText();
    els.jsonError.hidden = true;
  });

  function useText(text, source) {
    let parsed;
    try {
      parsed = JSON.parse(text);
    } catch (err) {
      els.jsonError.textContent = `${source} isn't valid JSON: ${err.message}`;
      els.jsonError.hidden = false;
      return false;
    }
    if (!isDict(parsed) || !Array.isArray(parsed.shelves)) {
      els.jsonError.textContent = `${source} needs a "shelves" list: {"shelves": [...]}.`;
      els.jsonError.hidden = false;
      return false;
    }
    data = parsed;
    renderEntries();
    saveDraft();
    return true;
  }

  els.apply.addEventListener('click', () => useText(els.json.value, 'The text'));

  $('dsOpen').addEventListener('click', () => els.file.click());
  els.file.addEventListener('change', () => {
    const file = els.file.files[0];
    if (!file) return;
    file.text().then(text => {
      if (!useText(text, file.name)) els.json.scrollIntoView({ block: 'center' });
    });
    els.file.value = '';
  });

  function startAgain() {
    if (!published) return;
    data = JSON.parse(published);
    try { localStorage.removeItem(DRAFT_KEY); } catch (err) { /* nothing saved */ }
    renderEntries();
    showDraftNote();
  }

  $('dsReload').addEventListener('click', () => {
    if (fileText() !== published && !confirm('Throw away your changes and start again from PortMaster-Info\'s file?')) return;
    startAgain();
  });
  $('dsDiscard').addEventListener('click', () => {
    if (confirm('Throw away your changes?')) startAgain();
  });

  $('dsCopy').addEventListener('click', event => {
    const button = event.currentTarget;
    const done = () => {
      button.innerHTML = '<i class="bi bi-check2"></i> Copied';
      setTimeout(() => { button.innerHTML = '<i class="bi bi-clipboard"></i> Copy'; }, 1500);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(fileText()).then(done, () => { els.json.select(); document.execCommand('copy'); done(); });
    } else {
      els.json.select();
      document.execCommand('copy');
      done();
    }
  });

  $('dsDownload').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([fileText()], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'discover_shelves.json';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  load().catch(err => {
    els.status.classList.add('is-error');
    els.status.textContent = `Couldn't load PortMaster-Info: ${err.message}`;
    loaded = true;
    renderEntries();
  });
})();
</script>
