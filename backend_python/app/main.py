from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from analytics.exports import export_csv, export_html_report, export_json
from backend_python.app.config import FRONTEND_DIR
from backend_python.app.models import BallObservation, CalibrationRequest, SessionSettings
from backend_python.app.session import manager


app = FastAPI(
    title="AetherTrack Pro X",
    description="AI Cricket Speed Radar Gun + 3D Ball Trajectory Intelligence Platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup() -> None:
    if not manager.sessions:
        manager.create()


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "platform": "AetherTrack Pro X"}


@app.post("/api/sessions")
async def create_session(settings: SessionSettings | None = None):
    session = manager.create(settings)
    return session.summary()


@app.get("/api/sessions")
async def list_sessions():
    return manager.list()


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    return _session(session_id).summary()


@app.post("/api/sessions/{session_id}/start")
async def start_session(session_id: str):
    return _session(session_id).start()


@app.post("/api/sessions/{session_id}/stop")
async def stop_session(session_id: str):
    return _session(session_id).stop()


@app.post("/api/sessions/{session_id}/reset")
async def reset_session(session_id: str):
    return _session(session_id).reset()


@app.post("/api/sessions/{session_id}/calibration")
async def calibrate(session_id: str, request: CalibrationRequest):
    session = _session(session_id)
    try:
        session.set_calibration(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "calibrated", "session_id": session_id}


@app.post("/api/sessions/{session_id}/phone-observation")
async def phone_observation(session_id: str, observation: BallObservation):
    session = _session(session_id)
    frame = session.ingest_phone_observation(observation)
    session.commit_frame(frame)
    return frame


@app.post("/api/sessions/{session_id}/upload")
async def upload_video(session_id: str, file: UploadFile = File(...)):
    session = _session(session_id)
    upload_dir = Path("exports") / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    target = upload_dir / f"{session.session_id}_{file.filename}"
    with target.open("wb") as handle:
        handle.write(await file.read())
    return {"status": "stored", "path": str(target), "note": "Batch video analysis hook is ready for detector integration."}


@app.get("/api/sessions/{session_id}/export/{kind}")
async def export_session(session_id: str, kind: str):
    session = _session(session_id)
    frames = list(session.frames)
    if kind == "csv":
        path = export_csv(frames, session.export_path("csv"))
    elif kind == "json":
        path = export_json(frames, session.export_path("json"))
    elif kind in {"html", "pdf"}:
        path = export_html_report(frames, session.export_path("html"))
    else:
        raise HTTPException(status_code=400, detail="kind must be csv, json, html, or pdf")
    return FileResponse(path, filename=path.name)


@app.websocket("/ws/analytics/{session_id}")
async def analytics_ws(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session = _session(session_id)
    try:
        while True:
            frame = session.next_frame()
            session.commit_frame(frame)
            await websocket.send_text(frame.model_dump_json())
            await asyncio.sleep(1.0 / max(session.settings.fps, 1.0))
    except WebSocketDisconnect:
        return


@app.websocket("/ws/video/{session_id}")
async def phone_video_ws(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session = _session(session_id)
    try:
        while True:
            payload = await websocket.receive_json()
            observation = BallObservation(**payload)
            frame = session.ingest_phone_observation(observation)
            session.commit_frame(frame)
            await websocket.send_text(frame.model_dump_json())
    except WebSocketDisconnect:
        return


@app.get("/")
async def index():
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        return JSONResponse({"status": "frontend missing", "expected": str(index_path)})
    return FileResponse(index_path)


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


def _session(session_id: str):
    try:
        return manager.get(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="session not found") from exc

