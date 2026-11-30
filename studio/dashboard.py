#!/usr/bin/env python3
"""Generate the interactive HTML publishing calendar dashboard from publishing-calendar.json."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


HTML_TEMPLATE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Calendario de Publicación — Psicología Faceless Studio</title>
  <style>
    :root {
      --bg: #0b0d12;
      --surface: #121620;
      --surface-2: #181d2a;
      --border: #262e40;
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
      padding: 28px 32px 64px;
    }
    .container { max-width: 1400px; margin: 0 auto; }
    header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }
    .eyebrow {
      font-size: 12px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--gold);
      font-weight: 700;
      margin-bottom: 6px;
    }
    h1 { font-size: 26px; font-weight: 700; letter-spacing: -0.02em; }
    .meta-sub { color: var(--muted); font-size: 13px; margin-top: 4px; }
    .header-actions { display: flex; gap: 10px; flex-wrap: wrap; }
    .btn {
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: border-color .15s, background .15s;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .btn:hover { border-color: var(--gold); background: #1e2536; }
    .btn-primary { background: rgba(212, 163, 89, 0.14); border-color: var(--gold); color: var(--gold); }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 12px;
      margin-bottom: 24px;
    }
    .kpi {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .kpi-label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
    .kpi-val { font-size: 28px; font-weight: 700; margin-top: 4px; }
    .kpi-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 20px;
    }
    .tabs { display: flex; flex-wrap: wrap; gap: 8px; }
    .tab {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 13px;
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
      padding: 8px 12px;
      border-radius: 8px;
      font-size: 13px;
      min-width: 240px;
    }
    .section-title {
      font-size: 15px;
      font-weight: 700;
      color: var(--gold);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin: 26px 0 12px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(410px, 1fr));
      gap: 16px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .card-top {
      display: grid;
      grid-template-columns: 150px 1fr;
      gap: 14px;
      padding: 14px;
      border-bottom: 1px solid var(--border);
    }
    .thumb-wrap {
      width: 150px;
      height: 100px;
      border-radius: 8px;
      overflow: hidden;
      background: #07090d;
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
    }
    .thumb-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .thumb-placeholder { color: var(--muted); font-size: 11px; text-align: center; padding: 8px; }
    .format-pill {
      position: absolute;
      bottom: 6px;
      left: 6px;
      background: rgba(11, 13, 18, 0.85);
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      padding: 2px 6px;
      border-radius: 4px;
      border: 1px solid rgba(255,255,255,0.16);
    }
    .badges { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
    .badge {
      font-size: 11px;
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
    .card-title { font-size: 15px; font-weight: 700; line-height: 1.35; margin-bottom: 6px; }
    .card-slug { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: var(--muted); }
    .card-body { padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
    .row-info {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
    }
    .row-info strong { color: var(--text); }
    .checks { display: flex; flex-wrap: wrap; gap: 6px; }
    .chk {
      font-size: 11px;
      padding: 2px 7px;
      border-radius: 6px;
      background: var(--surface-2);
      border: 1px solid var(--border);
    }
    .chk.ok { color: var(--green); border-color: rgba(16,185,129,.35); }
    .chk.miss { color: var(--red); border-color: rgba(239,68,68,.35); }
    .cmd-box {
      background: #080a0f;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      color: #cbd5e1;
      overflow-x: auto;
      white-space: nowrap;
    }
    .card-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding-top: 4px;
      margin-top: auto;
    }
    .btn-sm { padding: 5px 9px; font-size: 11px; border-radius: 6px; }
    .yt-box {
      background: rgba(16, 185, 129, 0.08);
      border: 1px solid rgba(16, 185, 129, 0.28);
      border-radius: 8px;
      padding: 8px 10px;
      font-size: 12px;
    }
    .yt-box a { color: var(--green); font-weight: 600; text-decoration: none; }
    .yt-box a:hover { text-decoration: underline; }
    .bridge-note {
      background: rgba(212, 163, 89, 0.09);
      border: 1px solid rgba(212, 163, 89, 0.25);
      border-radius: 8px;
      padding: 7px 10px;
      font-size: 11.5px;
      color: #f3d7a0;
    }
    .toast {
      position: fixed;
      bottom: 24px;
      right: 24px;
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
    }
    .toast.show { opacity: 1; }
    .guide-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
      margin-top: 28px;
      font-size: 13px;
      color: var(--muted);
    }
    .guide-box h3 { color: var(--text); font-size: 15px; margin-bottom: 8px; }
    .guide-box code {
      background: #080a0f;
      color: #e2e8f0;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 12px;
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <div class="eyebrow">Estudio Faceless · Control de Publicación</div>
        <h1>Calendario de Subidas y Estado de Videos</h1>
        <div class="meta-sub" id="meta-sub">Cargando datos...</div>
      </div>
      <div class="header-actions">
        <button class="btn" onclick="copyText('.venv\\\\Scripts\\\\python.exe studio/publishing_calendar.py scan; .venv\\\\Scripts\\\\python.exe studio/publishing_calendar.py auto-plan', 'Comando scan + auto-plan copiado')">Copiar: Re-escanear y Agendar</button>
        <button class="btn btn-primary" onclick="copyText('.venv\\\\Scripts\\\\python.exe studio/youtube_upload.py --upload-scheduled', 'Comando de subida automática copiado')">Copiar: Subir Agendados a YouTube</button>
      </div>
    </header>

    <section class="kpis" id="kpis"></section>

    <section class="toolbar">
      <div class="tabs" id="tabs"></div>
      <input class="search-box" id="search" type="search" placeholder="Buscar por título, slug o tag..." oninput="render()" />
    </section>

    <div id="content"></div>

    <section class="guide-box">
      <h3>Flujo Diario Rápido (PowerShell)</h3>
      <p style="margin-bottom:8px;">1. Detectar nuevos videos renderizados y asignar fechas automáticamente: <code>.venv\\Scripts\\python.exe studio/publishing_calendar.py scan; .venv\\Scripts\\python.exe studio/publishing_calendar.py auto-plan</code></p>
      <p style="margin-bottom:8px;">2. Simular subida sin consumir cuota de YouTube (Dry Run): <code>.venv\\Scripts\\python.exe studio/youtube_upload.py --upload-scheduled --dry-run</code></p>
      <p style="margin-bottom:8px;">3. Subir automáticamente a YouTube como <strong>Programado</strong> (título + descripción SEO + tags + miniatura + subtítulos .srt): <code>.venv\\Scripts\\python.exe studio/youtube_upload.py --upload-scheduled</code></p>
      <p>4. Sincronizar estado real y vistas desde YouTube: <code>.venv\\Scripts\\python.exe studio/youtube_upload.py --sync</code></p>
    </section>
  </div>
  <div class="toast" id="toast">Copiado</div>

  <script>
    const CALENDAR_DATA = __CALENDAR_JSON__;

    const STATUS_LABELS = {
      draft_in_progress: "Falta producir / QA",
      ready: "Listo sin fecha",
      scheduled_local: "Agendado (pendiente subir)",
      uploaded_private: "Subido en Privado",
      scheduled_youtube: "Programado en YouTube",
      published: "Publicado en YouTube"
    };

    const STATUS_ORDER = [
      "scheduled_local",
      "ready",
      "scheduled_youtube",
      "uploaded_private",
      "published",
      "draft_in_progress"
    ];

    let activeFilter = "all";

    function showToast(msg) {
      const t = document.getElementById("toast");
      t.textContent = msg;
      t.classList.add("show");
      setTimeout(() => t.classList.remove("show"), 2200);
    }

    function copyText(text, label) {
      navigator.clipboard.writeText(text).then(() => showToast(label || "Copiado al portapapeles"));
    }

    function escapeHtml(s) {
      return String(s || "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
    }

    function formatDate(iso) {
      if (!iso) return "Sin fecha asignada";
      const d = new Date(iso);
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleString("es-CO", {
        weekday: "short", year: "numeric", month: "short", day: "numeric",
        hour: "2-digit", minute: "2-digit"
      });
    }

    function renderKPIs(items) {
      const counts = {};
      for (const k of Object.keys(STATUS_LABELS)) counts[k] = 0;
      for (const it of items) counts[it.status] = (counts[it.status] || 0) + 1;

      const kpis = [
        { label: "Total videos", val: items.length, sub: `${items.filter(i => i.format === "long").length} largos · ${items.filter(i => i.format === "short").length} shorts/reels`, color: "var(--text)" },
        { label: "Pendientes de subir", val: counts.ready + counts.scheduled_local, sub: `${counts.scheduled_local} con fecha · ${counts.ready} sin fecha`, color: "var(--amber)" },
        { label: "Programados en YT", val: counts.scheduled_youtube + counts.uploaded_private, sub: `${counts.scheduled_youtube} programados · ${counts.uploaded_private} privados`, color: "var(--gold)" },
        { label: "Ya publicados", val: counts.published, sub: "En vivo en YouTube", color: "var(--green)" },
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
        { id: "pending_upload", label: `Por subir (${items.filter(i => ["ready","scheduled_local"].includes(i.status)).length})` },
        { id: "on_youtube", label: `En YouTube (${items.filter(i => ["uploaded_private","scheduled_youtube","published"].includes(i.status)).length})` },
        { id: "draft_in_progress", label: `Incompletos (${items.filter(i => i.status === "draft_in_progress").length})` }
      ];
      document.getElementById("tabs").innerHTML = filters.map(f => `
        <button class="tab ${activeFilter === f.id ? "active" : ""}" onclick="activeFilter='${f.id}'; render()">${f.label}</button>
      `).join("");
    }

    function matchesFilter(item, q) {
      if (activeFilter === "pending_upload" && !["ready", "scheduled_local"].includes(item.status)) return false;
      if (activeFilter === "on_youtube" && !["uploaded_private", "scheduled_youtube", "published"].includes(item.status)) return false;
      if (activeFilter === "draft_in_progress" && item.status !== "draft_in_progress") return false;
      if (!q) return true;
      const hay = [
        item.id, item.title, item.parent_id,
        ...(item.tags || []),
        ...(item.title_variants || [])
      ].join(" ").toLowerCase();
      return hay.includes(q);
    }

    function cardHtml(item) {
      const thumbPath = item.format === "short"
        ? (item.files.thumb_9x16_jpg || item.files.thumb_16x9_jpg)
        : (item.files.thumb_16x9_jpg || item.files.thumb_9x16_jpg);
      const thumbSrc = thumbPath ? `../../${thumbPath.replaceAll("\\\\", "/")}` : "";
      const dur = item.media?.duration_sec ? `${Math.floor(item.media.duration_sec / 60)}:${String(Math.round(item.media.duration_sec % 60)).padStart(2, "0")}` : "—";
      const size = item.media?.size_mb ? `${item.media.size_mb} MB` : "—";

      const reqs = [
        { ok: Boolean(item.files.video_mp4), label: "MP4" },
        { ok: Boolean(item.files.thumb_16x9_jpg), label: "Thumb 16:9" },
        { ok: Boolean(item.files.thumb_9x16_jpg), label: "Portada 9:16" },
        { ok: Boolean(item.files.srt), label: "SRT" },
        { ok: Boolean(item.files.publishing_kit), label: "Kit SEO" }
      ];

      const uploadCmd = `.venv\\\\Scripts\\\\python.exe studio/youtube_upload.py --id "${item.id}" --mode ${item.scheduled_for ? "scheduled" : "private"}`;

      const ytBlock = item.youtube?.video_id ? `
        <div class="yt-box">
          <strong>YouTube ID:</strong> <a href="${escapeHtml(item.youtube.url)}" target="_blank">${escapeHtml(item.youtube.video_id)}</a>
          ${item.youtube.publish_at ? ` · Sale: ${escapeHtml(formatDate(item.youtube.publish_at))}` : ""}
          ${typeof item.youtube.views === "number" ? ` · 👁️ ${item.youtube.views} vistas` : ""}
        </div>
      ` : "";

      const bridgeBlock = item.parent_id ? `
        <div class="bridge-note">
          🔗 Short puente hacia <strong>${escapeHtml(item.parent_id)}</strong>${item.bridge_hint ? ` (${escapeHtml(item.bridge_hint)})` : ""}. Recuerda vincular el "Video relacionado" en YouTube Studio.
        </div>
      ` : "";

      return `
        <article class="card">
          <div class="card-top">
            <div class="thumb-wrap">
              ${thumbSrc ? `<img src="${escapeHtml(thumbSrc)}" alt="${escapeHtml(item.title)}" />` : `<div class="thumb-placeholder">Sin miniatura</div>`}
              <span class="format-pill">${item.format === "short" ? "9:16 SHORT" : "16:9 LARGO"}</span>
            </div>
            <div>
              <div class="badges">
                <span class="badge st-${item.status}">${STATUS_LABELS[item.status] || item.status}</span>
                ${item.parent_id ? `<span class="badge" style="background:rgba(167,139,250,.12);color:#c4b5fd;border-color:rgba(167,139,250,.3);">Reel Puente</span>` : ""}
              </div>
              <div class="card-title">${escapeHtml(item.title || item.id)}</div>
              <div class="card-slug">${escapeHtml(item.id)}</div>
            </div>
          </div>
          <div class="card-body">
            <div class="row-info">
              <span>📅 <strong>${escapeHtml(formatDate(item.scheduled_for))}</strong></span>
              <span>⏱️ ${dur} · 💾 ${size}</span>
            </div>
            <div class="checks">
              ${reqs.map(r => `<span class="chk ${r.ok ? "ok" : "miss"}">${r.ok ? "✓" : "✕"} ${r.label}</span>`).join("")}
            </div>
            ${ytBlock}
            ${bridgeBlock}
            <div class="cmd-box" title="Comando para subir este video">${escapeHtml(uploadCmd)}</div>
            <div class="card-actions">
              <button class="btn btn-sm" onclick='copyText(${JSON.stringify(uploadCmd)}, "Comando de subida copiado")'>Copiar comando</button>
              ${item.description ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.description)}, "Descripción SEO copiada")'>Copiar SEO</button>` : ""}
              ${(item.tags && item.tags.length) ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.tags.join(","))}, "Tags copiados")'>Copiar Tags</button>` : ""}
              ${item.pinned_comment ? `<button class="btn btn-sm" onclick='copyText(${JSON.stringify(item.pinned_comment)}, "Comentario fijado copiado")'>Copiar Comentario</button>` : ""}
            </div>
          </div>
        </article>
      `;
    }

    function render() {
      const items = CALENDAR_DATA.items || [];
      document.getElementById("meta-sub").textContent =
        `Canal: ${CALENDAR_DATA.channel} · Zona horaria: ${CALENDAR_DATA.timezone} · Última actualización: ${formatDate(CALENDAR_DATA.updated_at)}`;
      renderKPIs(items);
      renderTabs(items);

      const q = (document.getElementById("search").value || "").trim().toLowerCase();
      const filtered = items.filter(it => matchesFilter(it, q));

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

      if (!html) {
        html = `<p style="color:var(--muted);padding:32px 0;">No hay videos que coincidan con el filtro actual.</p>`;
      }
      document.getElementById("content").innerHTML = html;
    }

    render();
  </script>
</body>
</html>
"""


def write_dashboard(calendar_data: dict[str, Any], out_html: Path) -> Path:
    """Render channels/psicologia/calendario.html with embedded calendar JSON."""
    payload = json.dumps(calendar_data, ensure_ascii=False, indent=2)
    # Prevent accidental </script> termination inside JSON strings
    payload = payload.replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__CALENDAR_JSON__", payload)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    return out_html
