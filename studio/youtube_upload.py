#!/usr/bin/env python3
"""Automated YouTube Data API v3 uploader and status sync for the studio calendar."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import Any

STUDIO_DIR = Path(__file__).resolve().parent
ROOT_DIR = STUDIO_DIR.parent
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from publishing_calendar import (  # noqa: E402
    DEFAULT_CALENDAR_PATH,
    DEFAULT_DASHBOARD_PATH,
    load_calendar,
    parse_tz,
    save_calendar,
    trim_tags_to_youtube_limit,
)

DEFAULT_CLIENT_SECRET = ROOT_DIR / "channels" / "psicologia" / "client_secret.json"
DEFAULT_TOKEN_PATH = ROOT_DIR / "channels" / "psicologia" / "youtube_token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]

DEFAULT_CATEGORY_ID = "27"  # Education
MAX_THUMB_BYTES = 2 * 1024 * 1024

SETUP_HELP = """
Falta el archivo de credenciales OAuth de Google:
  {secret_path}

Cómo obtenerlo gratis en 3 minutos (una sola vez):
1. Entra a https://console.cloud.google.com/ y crea o selecciona un proyecto.
2. Ve a "APIs y servicios" -> "Biblioteca", busca "YouTube Data API v3" y haz clic en HABILITAR.
3. Ve a "APIs y servicios" -> "Pantalla de consentimiento de OAuth":
   - Tipo: Externo (en modo Prueba) y agrega tu correo de YouTube como "Usuario de prueba".
4. Ve a "APIs y servicios" -> "Credenciales" -> "+ CREAR CREDENCIALES" -> "ID de cliente de OAuth":
   - Tipo de aplicación: "Aplicación de escritorio" (Desktop app).
5. Descarga el JSON y guárdalo exactamente en:
   {secret_path}
6. Luego ejecuta:
   .venv\\Scripts\\python.exe studio/youtube_upload.py --auth-check
"""


def get_youtube_service(client_secret: Path, token_path: Path):
    """Authenticate via Desktop OAuth2 and return a googleapiclient YouTube resource."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    if not client_secret.is_file():
        print(SETUP_HELP.format(secret_path=client_secret), file=sys.stderr)
        raise SystemExit(2)

    creds: Credentials | None = None
    if token_path.is_file():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def resolve_path(rel_or_abs: str | None) -> Path | None:
    if not rel_or_abs:
        return None
    p = Path(rel_or_abs)
    return p if p.is_absolute() else ROOT_DIR / p


def build_video_payload(
    item: dict[str, Any],
    mode: str,
    title_variant: int,
    category_id: str,
    language: str,
    tz_str: str,
) -> tuple[dict[str, Any], Path, Path | None, Path | None, list[str]]:
    """Validate local files and construct the YouTube videos.insert request body."""
    warnings: list[str] = []
    files = item.get("files", {})
    video_path = resolve_path(files.get("video_mp4"))
    if not video_path or not video_path.is_file():
        raise FileNotFoundError(f"No existe el archivo MP4 para '{item['id']}': {files.get('video_mp4')}")

    variants = item.get("title_variants") or []
    if 0 <= title_variant < len(variants):
        title = variants[title_variant]
    else:
        title = item.get("title") or item["slug"]
    if len(title) > 100:
        warnings.append(f"Título recortado de {len(title)} a 100 caracteres.")
        title = title[:97].rstrip() + "..."

    description = (item.get("description") or "").strip()
    if item.get("format") == "short" and "#shorts" not in description.lower():
        description = (description + "\n\n#Shorts").strip()
    if len(description) > 5000:
        warnings.append(f"Descripción recortada de {len(description)} a 5000 caracteres.")
        description = description[:4997] + "..."

    tags = trim_tags_to_youtube_limit(item.get("tags") or [], max_chars=490)

    # YouTube thumbnails.set expects 16:9 (1280x720); fall back to 9:16 if 16:9 is absent
    thumb_rel = files.get("thumb_16x9_jpg") or files.get("thumb_9x16_jpg")
    thumb_path = resolve_path(thumb_rel)
    if thumb_path and thumb_path.is_file():
        if thumb_path.stat().st_size > MAX_THUMB_BYTES:
            warnings.append(f"Miniatura supera 2 MB ({thumb_path.stat().st_size} bytes) y se omitirá.")
            thumb_path = None
    else:
        thumb_path = None

    srt_path = resolve_path(files.get("srt"))
    if srt_path and not srt_path.is_file():
        srt_path = None

    status_body: dict[str, Any] = {
        "selfDeclaredMadeForKids": False,
    }

    if mode == "scheduled":
        sched_raw = item.get("scheduled_for")
        if not sched_raw:
            raise ValueError(f"'{item['id']}' no tiene scheduled_for. Usa publishing_calendar.py auto-plan o --mode private.")
        sched_dt = dt.datetime.fromisoformat(sched_raw)
        if sched_dt.tzinfo is None:
            sched_dt = sched_dt.replace(tzinfo=parse_tz(tz_str))
        now = dt.datetime.now(sched_dt.tzinfo)
        if sched_dt <= now + dt.timedelta(minutes=5):
            raise ValueError(
                f"La fecha programada de '{item['id']}' ({sched_raw}) ya pasó o es muy cercana. "
                "Reagenda con publishing_calendar.py set o sube con --mode private."
            )
        status_body["privacyStatus"] = "private"
        status_body["publishAt"] = sched_dt.isoformat()
    elif mode in {"private", "unlisted", "public"}:
        status_body["privacyStatus"] = mode
    else:
        raise ValueError(f"Modo inválido: {mode}")

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": status_body,
    }
    return body, video_path, thumb_path, srt_path, warnings


def resumable_upload(request) -> dict[str, Any]:
    """Execute a resumable YouTube upload with progress logging and backoff."""
    from googleapiclient.errors import HttpError

    response = None
    retry = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"  Progreso de subida: {pct}%", flush=True)
        except HttpError as err:
            if err.resp.status in {500, 502, 503, 504} and retry < 5:
                retry += 1
                wait = 2 ** retry
                print(f"  Error temporal HTTP {err.resp.status}; reintentando en {wait}s...", flush=True)
                time.sleep(wait)
            else:
                raise
    return response


def upload_one_item(
    youtube,
    item: dict[str, Any],
    mode: str,
    title_variant: int,
    category_id: str,
    language: str,
    tz_str: str,
    playlist_id: str | None,
    post_comment: bool,
    skip_captions: bool,
    dry_run: bool,
) -> dict[str, Any] | None:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    body, video_path, thumb_path, srt_path, warnings = build_video_payload(
        item, mode, title_variant, category_id, language, tz_str
    )
    for w in warnings:
        print(f"  [AVISO] {w}")

    print(f"\n==> Preparando subida: {item['id']}")
    print(f"    Título: {body['snippet']['title']}")
    print(f"    Archivo: {video_path.relative_to(ROOT_DIR)} ({item.get('media', {}).get('size_mb', '?')} MB)")
    print(f"    Estado: {body['status']['privacyStatus']}" + (f" | publishAt: {body['status']['publishAt']}" if "publishAt" in body["status"] else ""))
    print(f"    Miniatura: {thumb_path.relative_to(ROOT_DIR) if thumb_path else 'Ninguna'}")
    print(f"    Subtítulos SRT: {srt_path.relative_to(ROOT_DIR) if (srt_path and not skip_captions) else 'Omitido'}")
    print(f"    Tags ({len(body['snippet']['tags'])}): {', '.join(body['snippet']['tags'][:6])}{'...' if len(body['snippet']['tags']) > 6 else ''}")

    if dry_run:
        print("    [DRY-RUN] Validación completa OK. No se envió nada a YouTube.")
        return None

    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = resumable_upload(req)
    video_id = resp["id"]
    print(f"  ✓ Video subido! ID: {video_id} -> https://youtu.be/{video_id}")

    if thumb_path:
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg"),
            ).execute()
            print("  ✓ Miniatura aplicada correctamente.")
        except HttpError as err:
            print(f"  [AVISO] No se pudo aplicar miniatura automática (HTTP {err.resp.status}): {err._get_reason()}")

    if srt_path and not skip_captions:
        try:
            youtube.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "language": language,
                        "name": f"Español ({item['slug']})",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(str(srt_path), mimetype="application/octet-stream"),
            ).execute()
            print("  ✓ Subtítulos SRT subidos.")
        except HttpError as err:
            print(f"  [AVISO] No se pudieron subir subtítulos SRT (HTTP {err.resp.status}): {err._get_reason()}")

    if playlist_id:
        try:
            youtube.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {"kind": "youtube#video", "videoId": video_id},
                    }
                },
            ).execute()
            print(f"  ✓ Agregado a playlist {playlist_id}.")
        except HttpError as err:
            print(f"  [AVISO] No se pudo agregar a playlist (HTTP {err.resp.status}): {err._get_reason()}")

    if post_comment and item.get("pinned_comment"):
        try:
            youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {"snippet": {"textOriginal": item["pinned_comment"]}},
                    }
                },
            ).execute()
            print("  ✓ Comentario inicial publicado (fíjalo con 1 clic en YouTube Studio).")
        except HttpError as err:
            print(f"  [AVISO] No se pudo publicar el comentario (HTTP {err.resp.status}): {err._get_reason()}")

    if item.get("parent_id"):
        print(f"  [RECORDATORIO] En YouTube Studio -> Detalles, enlaza 'Video relacionado' hacia '{item['parent_id']}'.")

    now_iso = dt.datetime.now().replace(microsecond=0).isoformat() + tz_str
    item["youtube"] = {
        "video_id": video_id,
        "url": f"https://youtu.be/{video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "privacy_status": body["status"]["privacyStatus"],
        "publish_at": body["status"].get("publishAt"),
        "uploaded_at": now_iso,
        "title_used": body["snippet"]["title"],
    }
    if "publishAt" in body["status"]:
        item["status"] = "scheduled_youtube"
    elif body["status"]["privacyStatus"] == "private":
        item["status"] = "uploaded_private"
    else:
        item["status"] = "published"

    return item["youtube"]


def cmd_auth_check(youtube) -> None:
    resp = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        print("Autenticado, pero la cuenta seleccionada no tiene un canal de YouTube creado.")
        return
    ch = items[0]
    sn = ch.get("snippet", {})
    st = ch.get("statistics", {})
    print(f"✓ Conectado al canal: {sn.get('title')} (ID: {ch.get('id')})")
    print(f"  Suscriptores: {st.get('subscriberCount', '?')} | Videos públicos: {st.get('videoCount', '?')} | Vistas: {st.get('viewCount', '?')}")


def cmd_sync(youtube, cal: dict[str, Any], calendar_path: Path, dashboard_path: Path) -> None:
    items = cal.get("items", [])
    yt_items = [it for it in items if (it.get("youtube") or {}).get("video_id")]
    if not yt_items:
        print("No hay videos con YouTube ID registrado para sincronizar.")
        return

    ids = [it["youtube"]["video_id"] for it in yt_items]
    by_vid: dict[str, dict[str, Any]] = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        resp = youtube.videos().list(part="snippet,status,statistics", id=",".join(chunk)).execute()
        for v in resp.get("items", []):
            by_vid[v["id"]] = v

    updated = 0
    for it in yt_items:
        vid = it["youtube"]["video_id"]
        v = by_vid.get(vid)
        if not v:
            continue
        st = v.get("status", {})
        stats = v.get("statistics", {})
        privacy = st.get("privacyStatus")
        publish_at = st.get("publishAt")

        it["youtube"]["privacy_status"] = privacy
        if publish_at:
            it["youtube"]["publish_at"] = publish_at
        if "viewCount" in stats:
            it["youtube"]["views"] = int(stats["viewCount"])
        if "likeCount" in stats:
            it["youtube"]["likes"] = int(stats["likeCount"])
        if "commentCount" in stats:
            it["youtube"]["comments"] = int(stats["commentCount"])

        if privacy == "public":
            it["status"] = "published"
        elif privacy == "private" and publish_at:
            it["status"] = "scheduled_youtube"
        elif privacy == "private":
            it["status"] = "uploaded_private"
        updated += 1

    save_calendar(cal, calendar_path, dashboard_path)
    print(f"✓ Sincronizados {updated} videos desde YouTube. Calendario y dashboard actualizados.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Subida automatizada de videos del estudio a YouTube.")
    p.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_PATH)
    p.add_argument("--dashboard", type=Path, default=DEFAULT_DASHBOARD_PATH)
    p.add_argument("--client-secret", type=Path, default=DEFAULT_CLIENT_SECRET)
    p.add_argument("--token", type=Path, default=DEFAULT_TOKEN_PATH)

    p.add_argument("--auth-check", action="store_true", help="Verifica autenticación OAuth y muestra el canal conectado.")
    p.add_argument("--sync", action="store_true", help="Sincroniza estado real (programado -> publicado) y vistas desde YouTube.")
    p.add_argument("--id", help="ID de un video específico a subir (ej. experimento-milgram).")
    p.add_argument("--upload-scheduled", action="store_true", help="Sube todos los videos en estado 'scheduled_local'.")
    p.add_argument("--limit", type=int, default=5, help="Máximo de videos por ejecución (cuota gratis YT ~6/día).")
    p.add_argument("--mode", choices=["scheduled", "private", "unlisted", "public"], default="scheduled")
    p.add_argument("--title-variant", type=int, default=0, help="Índice de título en publishing-kit.md (0=Principal, 1=B, 2=C).")
    p.add_argument("--category-id", default=DEFAULT_CATEGORY_ID, help="Categoría YouTube (27=Educación).")
    p.add_argument("--language", default="es", help="Idioma del video y subtítulos.")
    p.add_argument("--playlist", help="ID opcional de playlist para añadir los videos subidos.")
    p.add_argument("--post-comment", action="store_true", help="Publica automáticamente el comentario de engagement del kit.")
    p.add_argument("--skip-captions", action="store_true", help="No subir archivo .srt.")
    p.add_argument("--dry-run", action="store_true", help="Valida archivos y metadatos sin conectar ni subir a YouTube.")
    return p


def main() -> int:
    args = build_parser().parse_args()
    cal = load_calendar(args.calendar)
    tz_str = cal.get("timezone", "-05:00")

    if not any([args.auth_check, args.sync, args.id, args.upload_scheduled]):
        print("Especifica una acción: --auth-check, --id <slug>, --upload-scheduled o --sync.")
        return 1

    youtube = None if args.dry_run else get_youtube_service(args.client_secret, args.token)

    if args.auth_check:
        if args.dry_run:
            print("[DRY-RUN] Omitiendo auth-check.")
            return 0
        cmd_auth_check(youtube)
        return 0

    if args.sync:
        if args.dry_run:
            print("[DRY-RUN] Omitiendo sync.")
            return 0
        cmd_sync(youtube, cal, args.calendar, args.dashboard)
        return 0

    targets: list[dict[str, Any]] = []
    if args.id:
        match = next((it for it in cal.get("items", []) if it["id"] == args.id), None)
        if not match:
            print(f"Error: no existe '{args.id}' en {args.calendar}. Ejecuta publishing_calendar.py scan primero.", file=sys.stderr)
            return 1
        targets.append(match)
    elif args.upload_scheduled:
        targets = [
            it for it in sorted(cal.get("items", []), key=lambda x: x.get("scheduled_for") or "9999")
            if it.get("status") == "scheduled_local"
        ][: args.limit]
        if not targets:
            print("No hay videos en estado 'scheduled_local' pendientes por subir.")
            return 0

    uploaded_count = 0
    for item in targets:
        if (item.get("youtube") or {}).get("video_id") and not args.dry_run:
            print(f"Saltando '{item['id']}': ya tiene YouTube ID {item['youtube']['video_id']}.")
            continue
        res = upload_one_item(
            youtube=youtube,
            item=item,
            mode=args.mode,
            title_variant=args.title_variant,
            category_id=args.category_id,
            language=args.language,
            tz_str=tz_str,
            playlist_id=args.playlist,
            post_comment=args.post_comment,
            skip_captions=args.skip_captions,
            dry_run=args.dry_run,
        )
        if res is not None:
            uploaded_count += 1
            save_calendar(cal, args.calendar, args.dashboard)

    if not args.dry_run:
        print(f"\nListo: {uploaded_count} video(s) subidos y registrados en {args.calendar.relative_to(ROOT_DIR)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
