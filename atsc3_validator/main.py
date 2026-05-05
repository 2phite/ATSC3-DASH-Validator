from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import Optional
from pathlib import Path

from atsc3_validator.parser import MPDParser
from atsc3_validator.engine import run_validation
from atsc3_validator.segment import (
    fetch_and_parse_init,
    fetch_media_segments,
    parse_stsd_for_hvcc,
    parse_tkhd,
    parse_mdhd,
    parse_hdlr,
    parse_elst,
    resolve_segment_urls,
)
import atsc3_validator.rules  # noqa: F401 — triggers rule registration
import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title="ATSC3 DASH Stream Validator",
    description="Validate DASH streams against ATSC 3.0 / DASH-IF IOP specifications",
    version="0.1.0",
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

static_dir = BASE_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("report.html", {"request": request, "report": None})


def _build_segment_data(mpd):
    """Fetch and parse init + media segments for binary rules."""
    init_data = None
    segments = None

    if not mpd.base_url:
        return init_data, segments

    try:
        raw_init, init_boxes = fetch_and_parse_init(mpd, "video")
        if raw_init and init_boxes:
            hvcc = parse_stsd_for_hvcc(init_boxes)
            tkhd = parse_tkhd(init_boxes)
            mdhd = parse_mdhd(init_boxes)
            hdlr = parse_hdlr(init_boxes)
            has_elst = parse_elst(init_boxes)
            init_data = {
                "boxes": init_boxes,
                "hvcc": hvcc,
                "tkhd": tkhd,
                "mdhd": mdhd,
                "hdlr": hdlr,
                "has_elst": has_elst,
                "raw_size": len(raw_init),
            }
    except Exception as exc:
        logger.warning("Failed to fetch/parse init segment: %s", exc)

    try:
        urls = resolve_segment_urls(mpd)
        video_info = urls.get("video", {})
        media_segs = fetch_media_segments(mpd, "video", count=3)
        segments = {
            "media_segments": media_segs,
            "video_duration": video_info.get("duration", 0),
            "video_timescale": video_info.get("timescale", 1),
        }
    except Exception as exc:
        logger.warning("Failed to fetch media segments: %s", exc)

    return init_data, segments


@app.post("/", response_class=HTMLResponse)
async def validate(
    request: Request,
    url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    if url:
        mpd = await MPDParser.from_url(url)
    elif file:
        content = await file.read()
        mpd = MPDParser.from_bytes(content, source=file.filename)
    else:
        return templates.TemplateResponse(
            "report.html",
            {
                "request": request,
                "report": None,
                "error": "Please provide a URL or upload an MPD file.",
            },
        )

    init_data, segments = _build_segment_data(mpd)
    segments_available = init_data is not None or segments is not None
    report = run_validation(
        mpd,
        segments=segments,
        init_data=init_data,
        url=url or file.filename,
    )
    input_method = "url" if url else "upload"
    return templates.TemplateResponse(
        "report.html",
        {
            "request": request,
            "report": report,
            "segments_available": segments_available,
            "active_tab": input_method,
        },
    )


@app.post("/api/validate")
async def api_validate(
    url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    if url:
        mpd = await MPDParser.from_url(url)
    elif file:
        content = await file.read()
        mpd = MPDParser.from_bytes(content, source=file.filename)
    else:
        return JSONResponse(
            status_code=400,
            content={"error": "Provide a URL or upload an MPD file."},
        )

    init_data, segments = _build_segment_data(mpd)
    report = run_validation(
        mpd,
        segments=segments,
        init_data=init_data,
        url=url or file.filename,
    )
    return report.model_dump()
