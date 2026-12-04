#!/usr/bin/env python3
"""Generate the interactive HTML publishing calendar dashboard from publishing-calendar.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


HTML_TEMPLATE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Calendario de Contenido — Psicología Faceless Studio</title>
  <style>
    :root {
      --bg: #0b0d12;
      --surface: #121620;
      --surface-2: #181d2a;
      --surface-3: #202738;
      --border: #273043;
      --text: #eef2f8;
      --muted: #9aa5ba;
      --gold: #d4a359;
      --blue: #58a6ff;
      --green: #10b981;
      --amber: #f59e0b;
      --red: #ef4444;
      --purple: #a78bfa;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
      line-height: 1.5;
      padding: 24px 28px 64px;
    }
    .container { max-width: 1440px; margin: 0 auto; }
    header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      margin-bottom: 20px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--border);
    }
    .eyebrow {
      font-size: 11px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--gold);
      font-weight: 700;
      margin-bottom: 4px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .mode-pill {
      font-size: 10px;
      padding: 2px 8px;
      border-radius: 999px;
      letter-spacing: 0.04em;
    }
    .mode-live { background: rgba(16,185,129,.15); color: #6ee7b7; border: 1px solid rgba(16,185,129,.35); }
    .mode-static { background: rgba(245,158,11,.15); color: #fcd34d; border: 1px solid rgba(245,158,11,.35); }
    h1 { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }
    .meta-sub { color: var(--muted); font-size: 13px; margin-top: 4px; }
    .header-actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .btn {
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 8px 13px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: border-color .15s, background .15s;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .btn:hover { border-color: var(--gold); background: var(--surface-3); }
    .btn-primary { background: rgba(212, 163, 89, 0.15); border-color: var(--gold); color: var(--gold); }
    .btn-green { background: rgba(16, 185, 129, 0.14); border-color: rgba(16,185,129,.45); color: #6ee7b7; }
    .btn-sm { padding: 5px 9px; font-size: 11.5px; border-radius: 6px; }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }
    .kpi {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 13px 15px;
    }
    .kpi-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
    .kpi-val { font-size: 26px; font-weight: 700; margin-top: 3px; }
    .kpi-sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 18px;
    }
    .toolbar-left { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
    .view-switch {
      display: inline-flex;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 3px;
      gap: 3px;
    }
    .view-btn {
      background: transparent;
      border: none;
      color: var(--muted);
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .view-btn.active { background: var(--surface-3); color: var(--gold); }
    .tabs { display: flex; flex-wrap: wrap; gap: 6px; }
    .tab {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .tab.active {
      background: rgba(212, 163, 89, 0.16);
      border-color: var(--gold);
      color: var(--gold);
    }
    .search-box {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 7px 12px;
      border-radius: 8px;
      font-size: 13px;
      min-width: 230px;
    }

    /* Monthly Calendar Grid */
    .cal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
    }
    .cal-month-title { font-size: 18px; font-weight: 700; text-transform: capitalize; }
    .cal-grid {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      border-top: 1px solid var(--border);
      border-left: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      background: var(--surface);
    }
    .cal-dow {
      background: var(--surface-2);
      padding: 9px 10px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
      border-right: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
      text-align: center;
    }
    .cal-cell {
      min-height: 126px;
      padding: 8px;
      border-right: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 5px;
      background: var(--surface);
    }
    .cal-cell.other-month { background: #0d1017; opacity: 0.55; }
    .cal-cell.today { background: rgba(212, 163, 89, 0.06); }
    .cal-day-num {
      font-size: 12px;
      font-weight: 700;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .cal-cell.today .cal-day-num { color: var(--gold); }
    .cal-event {
      border-radius: 7px;
      padding: 6px 8px;
      font-size: 11.5px;
      cursor: pointer;
      border: 1px solid transparent;
      transition: transform .1s, border-color .15s;
      text-align: left;
    }
    .cal-event:hover { transform: translateY(-1px); border-color: var(--gold); }
    .cal-event-top { display: flex; justify-content: space-between; font-size: 10px; font-weight: 700; opacity: 0.9; margin-bottom: 2px; }
    .cal-event-title { font-weight: 600; line-height: 1.25; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .ev-scheduled_local { background: rgba(245,158,11,.14); color: #fde68a; border-color: rgba(245,158,11,.35); }
    .ev-scheduled_youtube { background: rgba(88,166,255,.15); color: #bfdbfe; border-color: rgba(88,166,255,.35); }
    .ev-published { background: rgba(16,185,129,.15); color: #a7f3d0; border-color: rgba(16,185,129,.35); }
    .ev-uploaded_private { background: rgba(167,139,250,.15); color: #ddd6fe; border-color: rgba(167,139,250,.35); }
    .ev-ready { background: rgba(148,163,184,.12); color: #e2e8f0; border-color: rgba(148,163,184,.3); }

    /* Cards Grid */
    .section-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--gold);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin: 22px 0 10px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
      gap: 14px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 13px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: border-color .15s;
    }
    .card:hover { border-color: #3c4a66; }
    .card-top {
      display: grid;
      grid-template-columns: 144px 1fr;
      gap: 12px;
      padding: 13px;
      border-bottom: 1px solid var(--border);
    }
    .thumb-wrap {
      width: 144px;
      height: 94px;
      border-radius: 8px;
      overflow: hidden;
      background: #07090d;
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
      cursor: pointer;
    }
    .thumb-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .thumb-placeholder { color: var(--muted); font-size: 11px; text-align: center; padding: 8px; }
    .format-pill {
      position: absolute;
      bottom: 5px;
      left: 5px;
      background: rgba(11, 13, 18, 0.88);
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      padding: 2px 6px;
      border-radius: 4px;
      border: 1px solid rgba(255,255,255,0.16);
    }
    .badges { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 6px; }
    .badge {
      font-size: 10.5px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid transparent;
    }
    .st-draft_in_progress { background: rgba(239,68,68,.12); color: #fca5a5; border-color: rgba(239,68,68,.35); }
    .st-ready { background: rgba(88,166,255,.12); color: #93c5fd; border-color: rgba(88,166,255,.35); }
    .st-scheduled_local { background: rgba(245,158,11,.14); color: #fcd34d; border-color: rgba(245,158,11,.35); }
    .st-uploaded_private { background: rgba(167,139,250,.14); color: #c4b5fd; border-color: rgba(167,139,250,.35); }
    .st-scheduled_youtube { background: rgba(212,163,89,.16); color: #f6d594; border-color: rgba(212,163,89,.45); }
    .st-published { background: rgba(16,185,129,.14); color: #6ee7b7; border-color: rgba(16,185,129,.4); }
    .card-title { font-size: 14.5px; font-weight: 700; line-height: 1.32; margin-bottom: 4px; cursor: pointer; }
    .card-title:hover { color: var(--gold); }
    .card-slug { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: var(--muted); }
    .card-body { padding: 12px 13px; display: flex; flex-direction: column; gap: 9px; flex: 1; }
    .row-info { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; font-size: 12px; color: var(--muted); }
    .row-info strong { color: var(--text); }
    .checks { display: flex; flex-wrap: wrap; gap: 5px; }
    .chk { font-size: 11px; padding: 2px 7px; border-radius: 6px; background: var(--surface-2); border: 1px solid var(--border); }
    .chk.ok { color: var(--green); border-color: rgba(16,185,129,.35); }
    .chk.miss { color: var(--red); border-color: rgba(239,68,68,.35); }
    .plat-row { display: flex; flex-wrap: wrap; gap: 6px; font-size: 11px; }
    .plat-chip {
      padding: 2px 8px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
    }
    .plat-chip.done { color: #6ee7b7; border-color: rgba(16,185,129,.4); background: rgba(16,185,129,.1); }
    .card-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 4px; }

    /* Drawer / Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(5, 7, 11, 0.76);
      display: none;
      justify-content: flex-end;
      z-index: 100;
    }
    .modal-backdrop.open { display: flex; }
    .drawer {
      width: min(620px, 100vw);
      height: 100vh;
      background: var(--surface);
      border-left: 1px solid var(--border);
      padding: 22px 24px 36px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .drawer-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; border-bottom: 1px solid var(--border); padding-bottom: 12px; }
    .drawer h2 { font-size: 18px; line-height: 1.3; }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field label { font-size: 11.5px; color: var(--muted); font-weight: 600; }
    .field input, .field select, .field textarea {
      background: #0b0e15;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 8px;
      padding: 8px 10px;
      font-size: 13px;
      font-family: inherit;
    }
    .field textarea { min-height: 76px; resize: vertical; }
    .plat-edit-grid { display: grid; gap: 8px; }
    .plat-edit-row {
      display: grid;
      grid-template-columns: 125px 1fr;
      gap: 8px;
      align-items: center;
      background: var(--surface-2);
      border: 1px solid var(--border);
      padding: 8px 10px;
      border-radius: 8px;
    }
    .plat-edit-row label { display: flex; align-items: center; gap: 7px; font-size: 12.5px; font-weight: 600; cursor: pointer; }
    .plat-edit-row input[type="url"], .plat-edit-row input[type="text"] {
      background: #0b0e15;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 6px;
      padding: 5px 8px;
      font-size: 12px;
      width: 100%;
    }
    .kit-box {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .kit-box h3 { font-size: 13px; color: var(--gold); text-transform: uppercase; letter-spacing: .06em; }
    .variant-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      background: #0b0e15;
      border: 1px solid var(--border);
      padding: 7px 9px;
      border-radius: 7px;
      font-size: 12.5px;
    }
    .path-line {
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      color: #cbd5e1;
      background: #080a0f;
      padding: 6px 8px;
      border-radius: 6px;
      border: 1px solid var(--border);
      word-break: break-all;
    }
    .toast {
      position: fixed;
      bottom: 22px;
      right: 22px;
      background: var(--gold);
      color: #0b0d12;
      font-weight: 700;
      font-size: 13px;
      padding: 10px 16px;
      border-radius: 8px;
      box-shadow: 0 10px 30px rgba(0,0,0,0.45);
      opacity: 0;
      pointer-events: none;
      transition: opacity .2s;
      z-index: 200;
    }
    .toast.show { opacity: 1; }
    @media (max-width: 900px) {
      .cal-grid { grid-template-columns: 1fr; }
      .cal-dow { display: none; }
      .form-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <div class="eyebrow">
          <span>Estudio Faceless · Control Manual de Publicaciones</span>
          <span class="mode-pill" id="mode-pill">Modo Local</span>
        </div>
        <h1>Calendario de Contenido: Qué Subir y Qué Ya Subiste</h1>
        <div class="meta-sub" id="meta-sub">Cargando inventario...</div>
      </div>
      <div class="header-actions" id="header-actions"></div>
    </header>

    <section class="kpis" id="kpis"></section>

    <section class="toolbar">
      <div class="toolbar-left">
        <div class="view-switch">
          <button class="view-btn active" id="vbtn-calendar" onclick="setView('calendar')">📅 Calendario Mensual</button>
          <button class="view-btn" id="vbtn-board" onclick="setView('board')">📋 Tablero / Lista</button>
        </div>
        <div class="tabs" id="tabs"></div>
      </div>
      <input class="search-box" id="search" type="search" placeholder="Buscar por título, slug o tag..." oninput="render()" />
    </section>

    <div id="content"></div>
  </div>

  <div class="modal-backdrop" id="modal" onclick="if(event.target===this) closeDrawer()">
    <aside class="drawer" id="drawer"></aside>
  </div>
  <div class="toast" id="toast">Listo</div>

  <script>
    const EMBEDDED_DATA = __CALENDAR_JSON__;
    const IS_LIVE_SERVER = location.protocol.startsWith("http");
    const STORAGE_KEY = "psico_studio_calendar_overrides_v1";

    const STATUS_LABELS = {
      draft_in_progress: "En producción",
      ready: "Listo (sin fecha)",
      scheduled_local: "Por subir (Agendado)",
      uploaded_private: "Subido en Privado",
      scheduled_youtube: "Programado en plataforma",
      published: "Ya publicado"
    };

    const STATUS_ORDER = [
      "scheduled_local",
      "ready",
      "scheduled_youtube",
      "uploaded_private",
      "published",
      "draft_in_progress"
    ];

    let CALENDAR_DATA = structuredClone(EMBEDDED_DATA);
    let currentView = "calendar";
    let activeFilter = "all";
    let currentMonthDate = initCalendarMonth();
    let activeItemId = null;

    function initCalendarMonth() {
      const dates = (EMBEDDED_DATA.items || [])
        .map(i => i.scheduled_for)
        .filter(Boolean)
        .sort();
      const ref = dates.length ? new Date(dates[0]) : new Date();
      return new Date(ref.getFullYear(), ref.getMonth(), 1);
    }

    function applyLocalOverridesIfStatic() {
      if (IS_LIVE_SERVER) return;
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const ov = JSON.parse(raw);
        for (const it of CALENDAR_DATA.items || []) {
          if (ov[it.id]) Object.assign(it, ov[it.id]);
        }
      } catch (_) {}
    }

    function saveLocalOverride(item) {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        const ov = raw ? JSON.parse(raw) : {};
        ov[item.id] = {
          status: item.status,
          scheduled_for: item.scheduled_for,
          platforms: item.platforms,
          notes: item.notes,
          selected_title_variant: item.selected_title_variant
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(ov));
      } catch (_) {}
    }

    function showToast(msg) {
      const t = document.getElementById("toast");
      t.textContent = msg;
      t.classList.add("show");
      setTimeout(() => t.classList.remove("show"), 2200);
    }

    function copyText(text, label) {
      navigator.clipboard.writeText(text).then(() => showToast(label || "Copiado"));
    }

    function escapeHtml(s) {
      return String(s || "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }

    function assetUrl(relPath) {
      if (!relPath) return "";
      const clean = relPath.replaceAll("\\\\", "/");
      return IS_LIVE_SERVER ? `/${clean}` : `../../${clean}`;
    }

    function formatDate(iso) {
      if (!iso) return "Sin fecha";
      const d = new Date(iso);
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleString("es-CO", {
        weekday: "short", month: "short", day: "numeric",
        hour: "2-digit", minute: "2-digit"
      });
    }

    function toDatetimeLocalValue(iso) {
      if (!iso) return "";
      return iso.slice(0, 16);
    }

    function setView(v) {
      currentView = v;
      document.getElementById("vbtn-calendar").classList.toggle("active", v === "calendar");
      document.getElementById("vbtn-board").classList.toggle("active", v === "board");
      render();
    }

    async function liveScan() {
      if (!IS_LIVE_SERVER) {
        copyText(".venv\\\\Scripts\\\\python.exe studio/publishing_calendar.py scan", "Comando scan copiado");
        return;
      }
      const r = await fetch("/api/scan", { method: "POST" });
      CALENDAR_DATA = await r.json();
      showToast("Inventario actualizado desde projects/ y renders/");
      render();
    }

    async function liveAutoPlan() {
      if (!IS_LIVE_SERVER) {
        copyText(".venv\\\\Scripts\\\\python.exe studio/publishing_calendar.py auto-plan", "Comando auto-plan copiado");
        return;
      }
      const r = await fetch("/api/auto-plan", { method: "POST" });
      CALENDAR_DATA = await r.json();
      showToast("Fechas asignadas a los videos listos");
      render();
    }

    async function openRenderFolder(item) {
      const folder = item.files?.render_dir || item.files?.project_dir;
      if (!folder) return;
      if (IS_LIVE_SERVER) {
        await fetch("/api/open-folder", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ path: folder })
        });
        showToast("Abriendo carpeta en el Explorador...");
      } else {
        copyText(folder.replaceAll("/", "\\\\"), "Ruta de carpeta copiada");
      }
    }

    function renderHeaderActions() {
      const pill = document.getElementById("mode-pill");
      if (IS_LIVE_SERVER) {
        pill.textContent = "Conectado (guarda en JSON)";
        pill.className = "mode-pill mode-live";
      } else {
        pill.textContent = "Archivo estático (usa npm run cal para guardar en disco)";
        pill.className = "mode-pill mode-static";
      }

      document.getElementById("header-actions").innerHTML = IS_LIVE_SERVER
        ? `
          <button class="btn" onclick="liveScan()">🔄 Re-escanear Videos</button>
          <button class="btn btn-primary" onclick="liveAutoPlan()">✨ Auto-agendar Pendientes</button>
        `
        : `
          <button class="btn" onclick="copyText('npm run cal', 'Copiado: npm run cal')">▶ Iniciar Modo Editable (npm run cal)</button>
          <button class="btn btn-primary" onclick="copyText('npm run cal:plan', 'Comando copiado')">Copiar: Re-escanear y Agendar</button>
        `;
    }

    function renderKPIs(items) {
      const counts = {};
      for (const k of Object.keys(STATUS_LABELS)) counts[k] = 0;
      for (const it of items) counts[it.status] = (counts[it.status] || 0) + 1;

      const kpis = [
        { label: "Total proyectos", val: items.length, sub: `${items.filter(i => i.format === "long").length} largos · ${items.filter(i => i.format === "short").length} shorts/reels`, color: "var(--text)" },
        { label: "Por subir tú", val: counts.ready + counts.scheduled_local, sub: `${counts.scheduled_local} con fecha · ${counts.ready} sin fecha`, color: "var(--amber)" },
        { label: "Programados", val: counts.scheduled_youtube + counts.uploaded_private, sub: "Listos esperando fecha de salida", color: "var(--blue)" },
        { label: "Ya publicados", val: counts.published, sub: "Subidos y en vivo", color: "var(--green)" },
        { label: "En producción", val: counts.draft_in_progress, sub: "Falta render, portada o kit", color: "var(--red)" }
      ];

      document.getElementById("kpis").innerHTML = kpis.map(k => `
        <div class="kpi">
          <div class="kpi-label">${k.label}</div>
          <div class="kpi-val" style="color:${k.color}">${k.val}</div>
          <div class="kpi-sub">${k.sub}</div>
        </div>
      `).join("");
    }

    function renderTabs(items) {
      const filters = [
        { id: "all", label: `Todos (${items.length})` },
        { id: "pending", label: `Por subir (${items.filter(i => ["ready","scheduled_local"].includes(i.status)).length})` },
        { id: "done", label: `Ya subidos (${items.filter(i => ["uploaded_private","scheduled_youtube","published"].includes(i.status)).length})` },
        { id: "draft_in_progress", label: `En producción (${items.filter(i => i.status === "draft_in_progress").length})` }
      ];
      document.getElementById("tabs").innerHTML = filters.map(f => `
        <button class="tab ${activeFilter === f.id ? "active" : ""}" onclick="activeFilter='${f.id}'; render()">${f.label}</button>
      `).join("");
    }

    function matchesFilter(item, q) {
      if (activeFilter === "pending" && !["ready", "scheduled_local"].includes(item.status)) return false;
      if (activeFilter === "done" && !["uploaded_private", "scheduled_youtube", "published"].includes(item.status)) return false;
      if (activeFilter === "draft_in_progress" && item.status !== "draft_in_progress") return false;
      if (!q) return true;
      const hay = [item.id, item.title, item.parent_id, ...(item.tags || []), ...(item.title_variants || [])].join(" ").toLowerCase();
      return hay.includes(q);
    }

    function shiftMonth(delta) {
      currentMonthDate = new Date(currentMonthDate.getFullYear(), currentMonthDate.getMonth() + delta, 1);
      render();
    }

    function renderMonthlyCalendar(filtered) {
      const year = currentMonthDate.getFullYear();
      const month = currentMonthDate.getMonth();
      const monthName = currentMonthDate.toLocaleDateString("es-CO", { month: "long", year: "numeric" });

      const firstDay = new Date(year, month, 1);
      // Monday = 0 .. Sunday = 6
      const startOffset = (firstDay.getDay() + 6) % 7;
      const gridStart = new Date(year, month, 1 - startOffset);

      const eventsByDay = {};
      const unscheduled = [];
      for (const it of filtered) {
        if (!it.scheduled_for) {
          unscheduled.push(it);
          continue;
        }
        const dayKey = it.scheduled_for.slice(0, 10);
        if (!eventsByDay[dayKey]) eventsByDay[dayKey] = [];
        eventsByDay[dayKey].push(it);
      }

      const todayKey = new Date().toISOString().slice(0, 10);
      const dows = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
      let cellsHtml = dows.map(d => `<div class="cal-dow">${d}</div>`).join("");

      for (let i = 0; i < 42; i++) {
        const d = new Date(gridStart.getFullYear(), gridStart.getMonth(), gridStart.getDate() + i);
        const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
        const inMonth = d.getMonth() === month;
        const isToday = key === todayKey;
        const dayEvents = (eventsByDay[key] || []).sort((a, b) => (a.scheduled_for || "").localeCompare(b.scheduled_for || ""));

        const evHtml = dayEvents.map(it => {
          const hhmm = (it.scheduled_for || "").slice(11, 16);
          const plats = it.platforms || {};
          const doneIcons = [
            plats.youtube?.done ? "YT" : "",
            plats.instagram?.done ? "IG" : "",
            plats.tiktok?.done ? "TK" : ""
          ].filter(Boolean).join("·");
          return `
            <button class="cal-event ev-${it.status}" onclick='openDrawer(${JSON.stringify(it.id)})'>
              <div class="cal-event-top">
                <span>${hhmm} · ${it.format === "short" ? "9:16" : "16:9"}</span>
                <span>${doneIcons ? "✓ " + doneIcons : (it.parent_id ? "Puente" : "")}</span>
              </div>
              <div class="cal-event-title">${escapeHtml(it.title || it.id)}</div>
            </button>
          `;
        }).join("");

        cellsHtml += `
          <div class="cal-cell ${inMonth ? "" : "other-month"} ${isToday ? "today" : ""}">
            <div class="cal-day-num"><span>${d.getDate()}</span></div>
            ${evHtml}
          </div>
        `;
      }

      let html = `
        <div class="cal-header">
          <div class="cal-month-title">${escapeHtml(monthName)}</div>
          <div style="display:flex;gap:8px;">
            <button class="btn btn-sm" onclick="shiftMonth(-1)">◀ Anterior</button>
            <button class="btn btn-sm" onclick="currentMonthDate = initCalendarMonth(); render()">Mes activo</button>
            <button class="btn btn-sm" onclick="shiftMonth(1)">Siguiente ▶</button>
          </div>
        </div>
        <div class="cal-grid">${cellsHtml}</div>
      `;

      if (unscheduled.length) {
        html += `<div class="section-title">Sin fecha asignada o en producción <span style="color:var(--muted);font-size:12px;">(${unscheduled.length})</span></div>`;
        html += `<div class="grid">${unscheduled.map(cardHtml).join("")}</div>`;
      }
      return html;
    }

    function cardHtml(item) {
      const thumbPath = item.format === "short"
        ? (item.files.thumb_9x16_jpg || item.files.thumb_16x9_jpg)
        : (item.files.thumb_16x9_jpg || item.files.thumb_9x16_jpg);
      const thumbSrc = assetUrl(thumbPath);
      const dur = item.media?.duration_sec ? `${Math.floor(item.media.duration_sec / 60)}:${String(Math.round(item.media.duration_sec % 60)).padStart(2, "0")}` : "—";
      const size = item.media?.size_mb ? `${item.media.size_mb} MB` : "—";

      const reqs = [
        { ok: Boolean(item.files.video_mp4), label: "MP4" },
        { ok: Boolean(item.files.thumb_16x9_jpg), label: "16:9" },
        { ok: Boolean(item.files.thumb_9x16_jpg), label: "9:16" },
        { ok: Boolean(item.files.srt), label: "SRT" },
        { ok: Boolean(item.files.publishing_kit), label: "Kit SEO" }
      ];

      const plats = item.platforms || {};
      const platChips = [
        { key: "youtube", name: "YouTube" },
        { key: "instagram", name: "IG Reels" },
        { key: "tiktok", name: "TikTok" }
      ].map(p => `<span class="plat-chip ${plats[p.key]?.done ? "done" : ""}">${plats[p.key]?.done ? "✓" : "○"} ${p.name}</span>`).join("");

      return `
        <article class="card">
          <div class="card-top">
            <div class="thumb-wrap" onclick='openDrawer(${JSON.stringify(item.id)})'>
              ${thumbSrc ? `<img src="${escapeHtml(thumbSrc)}" alt="${escapeHtml(item.title)}" />` : `<div class="thumb-placeholder">Sin miniatura</div>`}
              <span class="format-pill">${item.format === "short" ? "9:16" : "16:9"}</span>
            </div>
            <div>
              <div class="badges">
                <span class="badge st-${item.status}">${STATUS_LABELS[item.status] || item.status}</span>
                ${item.parent_id ? `<span class="badge" style="background:rgba(167,139,250,.12);color:#c4b5fd;border-color:rgba(167,139,250,.3);">Puente</span>` : ""}
              </div>
              <div class="card-title" onclick='openDrawer(${JSON.stringify(item.id)})'>${escapeHtml(item.title || item.id)}</div>
              <div class="card-slug">${escapeHtml(item.id)}</div>
            </div>
          </div>
          <div class="card-body">
            <div class="row-info">
              <span>📅 <strong>${escapeHtml(formatDate(item.scheduled_for))}</strong></span>
              <span>⏱️ ${dur} · 💾 ${size}</span>
            </div>
            <div class="checks">${reqs.map(r => `<span class="chk ${r.ok ? "ok" : "miss"}">${r.ok ? "✓" : "✕"} ${r.label}</span>`).join("")}</div>
            <div class="plat-row">${platChips}</div>
            <div class="card-actions">
              <button class="btn btn-sm btn-primary" onclick='openDrawer(${JSON.stringify(item.id)})'>Abrir / Marcar Subida</button>
              ${item.description ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.description)}, "Descripción SEO copiada")'>Copiar SEO</button>` : ""}
              ${(item.tags && item.tags.length) ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.tags.join(","))}, "Tags copiados")'>Copiar Tags</button>` : ""}
            </div>
          </div>
        </article>
      `;
    }

    function openDrawer(itemId) {
      activeItemId = itemId;
      const item = (CALENDAR_DATA.items || []).find(i => i.id === itemId);
      if (!item) return;

      const variants = item.title_variants && item.title_variants.length ? item.title_variants : [item.title || item.id];
      const plats = item.platforms || { youtube: {}, instagram: {}, tiktok: {} };

      document.getElementById("drawer").innerHTML = `
        <div class="drawer-head">
          <div>
            <div class="card-slug">${escapeHtml(item.id)} · ${item.format === "short" ? "9:16 Short/Reel" : "16:9 Largo"}</div>
            <h2>${escapeHtml(item.title || item.id)}</h2>
          </div>
          <button class="btn btn-sm" onclick="closeDrawer()">✕ Cerrar</button>
        </div>

        <div class="form-grid">
          <div class="field">
            <label>Estado de publicación</label>
            <select id="ed-status">
              ${Object.entries(STATUS_LABELS).map(([k, v]) => `<option value="${k}" ${item.status === k ? "selected" : ""}>${v}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label>Fecha y hora programada</label>
            <input id="ed-date" type="datetime-local" value="${escapeHtml(toDatetimeLocalValue(item.scheduled_for))}" />
          </div>
        </div>

        <div class="field">
          <label>Dónde ya lo subiste (marca y pega el link si ya lo tienes)</label>
          <div class="plat-edit-grid">
            <div class="plat-edit-row">
              <label><input type="checkbox" id="ed-yt-done" ${plats.youtube?.done ? "checked" : ""} /> YouTube</label>
              <input type="url" id="ed-yt-url" placeholder="https://youtu.be/..." value="${escapeHtml(plats.youtube?.url || "")}" />
            </div>
            <div class="plat-edit-row">
              <label><input type="checkbox" id="ed-ig-done" ${plats.instagram?.done ? "checked" : ""} /> IG Reels</label>
              <input type="url" id="ed-ig-url" placeholder="https://www.instagram.com/reel/..." value="${escapeHtml(plats.instagram?.url || "")}" />
            </div>
            <div class="plat-edit-row">
              <label><input type="checkbox" id="ed-tk-done" ${plats.tiktok?.done ? "checked" : ""} /> TikTok</label>
              <input type="url" id="ed-tk-url" placeholder="https://www.tiktok.com/..." value="${escapeHtml(plats.tiktok?.url || "")}" />
            </div>
          </div>
        </div>

        <div class="field">
          <label>Notas personales</label>
          <textarea id="ed-notes" placeholder="Ej. Subido a YT Studio para el martes, pendiente fijar comentario...">${escapeHtml(item.notes || "")}</textarea>
        </div>

        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button class="btn btn-green" onclick="saveDrawer()">💾 Guardar cambios en calendario</button>
          <button class="btn" onclick='openRenderFolder(CALENDAR_DATA.items.find(i=>i.id===activeItemId))'>📂 ${IS_LIVE_SERVER ? "Abrir carpeta del video" : "Copiar ruta de carpeta"}</button>
        </div>

        <div class="kit-box">
          <h3>Archivos para arrastrar a YouTube Studio</h3>
          <div class="path-line">MP4: ${escapeHtml(item.files.video_mp4 || "Falta renderizar")}</div>
          <div class="path-line">Thumb 16:9: ${escapeHtml(item.files.thumb_16x9_jpg || "No")}</div>
          <div class="path-line">Portada 9:16: ${escapeHtml(item.files.thumb_9x16_jpg || "No")}</div>
          <div class="path-line">Subtítulos SRT: ${escapeHtml(item.files.srt || "No")}</div>
        </div>

        <div class="kit-box">
          <h3>Kit de Copiado Rápido (1 clic)</h3>
          ${variants.map((v, idx) => `
            <div class="variant-item">
              <span><strong>${idx === 0 ? "Principal" : "Variante " + String.fromCharCode(65 + idx)}:</strong> ${escapeHtml(v)}</span>
              <button class="btn btn-sm" onclick='copyText(${JSON.stringify(v)}, "Título copiado")'>Copiar</button>
            </div>
          `).join("")}
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:4px;">
            ${item.description ? `<button class="btn btn-sm btn-primary" onclick='copyText(${JSON.stringify(item.description)}, "Descripción SEO copiada")'>Copiar Descripción SEO</button>` : ""}
            ${(item.tags && item.tags.length) ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.tags.join(","))}, "Tags copiados")'>Copiar Tags (${item.tags.length})</button>` : ""}
            ${item.pinned_comment ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.pinned_comment)}, "Comentario fijado copiado")'>Copiar Comentario Fijado</button>` : ""}
            ${item.reel_caption ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.reel_caption)}, "Caption IG/TikTok copiado")'>Copiar Caption IG/TikTok</button>` : ""}
          </div>
          ${item.parent_id ? `<div style="font-size:12px;color:#fcd34d;">🔗 En YouTube Studio → Video relacionado: enlazar con <strong>${escapeHtml(item.parent_id)}</strong>${item.bridge_hint ? " (" + escapeHtml(item.bridge_hint) + ")" : ""}.</div>` : ""}
        </div>
      `;

      document.getElementById("modal").classList.add("open");
    }

    function closeDrawer() {
      document.getElementById("modal").classList.remove("open");
      activeItemId = null;
    }

    async function saveDrawer() {
      const item = (CALENDAR_DATA.items || []).find(i => i.id === activeItemId);
      if (!item) return;

      const tz = CALENDAR_DATA.timezone || "-05:00";
      const dateVal = document.getElementById("ed-date").value;
      const payload = {
        id: item.id,
        status: document.getElementById("ed-status").value,
        scheduled_for: dateVal ? `${dateVal}:00${tz}` : null,
        notes: document.getElementById("ed-notes").value,
        platforms: {
          youtube: { done: document.getElementById("ed-yt-done").checked, url: document.getElementById("ed-yt-url").value.trim() },
          instagram: { done: document.getElementById("ed-ig-done").checked, url: document.getElementById("ed-ig-url").value.trim() },
          tiktok: { done: document.getElementById("ed-tk-done").checked, url: document.getElementById("ed-tk-url").value.trim() }
        }
      };

      if (IS_LIVE_SERVER) {
        const res = await fetch("/api/item", {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        CALENDAR_DATA = await res.json();
        showToast("Guardado en publishing-calendar.json");
      } else {
        Object.assign(item, payload);
        saveLocalOverride(item);
        showToast("Guardado en navegador (usa npm run cal para guardar en JSON)");
      }
      closeDrawer();
      render();
    }

    function renderBoard(filtered) {
      const groups = {};
      for (const st of STATUS_ORDER) groups[st] = [];
      for (const it of filtered) {
        if (!groups[it.status]) groups[it.status] = [];
        groups[it.status].push(it);
      }

      let html = "";
      for (const st of STATUS_ORDER) {
        const list = groups[st] || [];
        if (!list.length) continue;
        list.sort((a, b) => (a.scheduled_for || "9999").localeCompare(b.scheduled_for || "9999"));
        html += `<div class="section-title">${STATUS_LABELS[st] || st} <span style="color:var(--muted);font-size:12px;">(${list.length})</span></div>`;
        html += `<div class="grid">${list.map(cardHtml).join("")}</div>`;
      }
      return html || `<p style="color:var(--muted);padding:32px 0;">No hay videos que coincidan con el filtro.</p>`;
    }

    function render() {
      const items = CALENDAR_DATA.items || [];
      document.getElementById("meta-sub").textContent =
        `Canal: ${CALENDAR_DATA.channel} · Zona horaria: ${CALENDAR_DATA.timezone} · Actualizado: ${formatDate(CALENDAR_DATA.updated_at)}`;
      renderHeaderActions();
      renderKPIs(items);
      renderTabs(items);

      const q = (document.getElementById("search").value || "").trim().toLowerCase();
      const filtered = items.filter(it => matchesFilter(it, q));
      document.getElementById("content").innerHTML =
        currentView === "calendar" ? renderMonthlyCalendar(filtered) : renderBoard(filtered);
    }

    applyLocalOverridesIfStatic();
    render();
  </script>
</body>
</html>
"""


def render_dashboard_html(calendar_data: dict[str, Any]) -> str:
    """Return rendered HTML string for the interactive calendar dashboard."""
    payload = json.dumps(calendar_data, ensure_ascii=False, indent=2)
    payload = payload.replace("</", "<\\/")
    return HTML_TEMPLATE.replace("__CALENDAR_JSON__", payload)


def write_dashboard(calendar_data: dict[str, Any], out_html: Path) -> Path:
    """Write channels/psicologia/calendario.html with embedded calendar JSON."""
    html = render_dashboard_html(calendar_data)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    return out_html
