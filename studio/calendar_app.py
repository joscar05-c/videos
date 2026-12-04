#!/usr/bin/env python3
"""Local interactive web calendar server for tracking video production and manual uploads."""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

STUDIO_DIR = Path(__file__).resolve().parent
ROOT_DIR = STUDIO_DIR.parent
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from dashboard import render_dashboard_html  # noqa: E402
from publishing_calendar import (  # noqa: E402
    DEFAULT_CALENDAR_PATH,
    DEFAULT_DASHBOARD_PATH,
    STATUS_LABELS,
    cmd_auto_plan,
    cmd_scan,
    load_calendar,
    save_calendar,
)

app = FastAPI(title="Psicología Faceless Studio — Calendario")

if (ROOT_DIR / "renders").exists():
    app.mount("/renders", StaticFiles(directory=str(ROOT_DIR / "renders")), name="renders")
if (ROOT_DIR / "projects").exists():
    app.mount("/projects", StaticFiles(directory=str(ROOT_DIR / "projects")), name="projects")


class PlatformEntry(BaseModel):
    done: bool = False
    url: str = ""


class ItemPatch(BaseModel):
    id: str
    status: str | None = None
    scheduled_for: str | None = None
    notes: str | None = None
    platforms: dict[str, PlatformEntry] | None = None


class OpenFolderReq(BaseModel):
    path: str


@app.get("/", response_class=HTMLResponse)
def get_home() -> HTMLResponse:
    if not DEFAULT_CALENDAR_PATH.is_file():
        cal = cmd_scan(DEFAULT_CALENDAR_PATH, DEFAULT_DASHBOARD_PATH)
    else:
        cal = load_calendar(DEFAULT_CALENDAR_PATH)
    return HTMLResponse(render_dashboard_html(cal))


@app.get("/api/calendar")
def api_get_calendar() -> JSONResponse:
    cal = load_calendar(DEFAULT_CALENDAR_PATH)
    return JSONResponse(cal)


@app.post("/api/scan")
def api_scan() -> JSONResponse:
    cal = cmd_scan(DEFAULT_CALENDAR_PATH, DEFAULT_DASHBOARD_PATH)
    return JSONResponse(cal)


@app.post("/api/auto-plan")
def api_auto_plan() -> JSONResponse:
    cmd_auto_plan(DEFAULT_CALENDAR_PATH, DEFAULT_DASHBOARD_PATH)
    return JSONResponse(load_calendar(DEFAULT_CALENDAR_PATH))


@app.patch("/api/item")
def api_patch_item(patch: ItemPatch) -> JSONResponse:
    cal = load_calendar(DEFAULT_CALENDAR_PATH)
    target: dict[str, Any] | None = next((it for it in cal["items"] if it["id"] == patch.id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Item '{patch.id}' not found")

    if patch.status is not None:
        if patch.status not in STATUS_LABELS:
            raise HTTPException(status_code=400, detail=f"Invalid status: {patch.status}")
        target["status"] = patch.status

    target["scheduled_for"] = patch.scheduled_for

    if patch.notes is not None:
        target["notes"] = patch.notes

    if patch.platforms is not None:
        target["platforms"] = {
            k: {"done": v.done, "url": v.url}
            for k, v in patch.platforms.items()
        }
        yt_info = patch.platforms.get("youtube")
        if yt_info and yt_info.url:
            target["youtube"] = {**(target.get("youtube") or {}), "url": yt_info.url}

    save_calendar(cal, DEFAULT_CALENDAR_PATH, DEFAULT_DASHBOARD_PATH)
    return JSONResponse(cal)


@app.post("/api/open-folder")
def api_open_folder(req: OpenFolderReq) -> dict[str, str]:
    candidate = (ROOT_DIR / req.path).resolve()
    root_resolved = ROOT_DIR.resolve()
    if not candidate.is_relative_to(root_resolved) or not candidate.exists():
        raise HTTPException(status_code=404, detail="Folder not found inside workspace")
    if hasattr(os, "startfile"):
        os.startfile(str(candidate))
    return {"opened": str(candidate)}


def main() -> int:
    p = argparse.ArgumentParser(description="Servidor local del calendario visual de contenido.")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    cmd_scan(DEFAULT_CALENDAR_PATH, DEFAULT_DASHBOARD_PATH)
    url = f"http://{args.host}:{args.port}"
    print(f"Calendario listo en {url} (Ctrl+C para detener)")
    if not args.no_browser:
        webbrowser.open(url)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
