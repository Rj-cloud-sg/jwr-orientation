from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import attempts, auth, hr, me, modules, scenarios

app = FastAPI(title="JWR Practice")
app.include_router(auth.router)
app.include_router(attempts.router)
app.include_router(scenarios.router)
app.include_router(hr.router)
app.include_router(me.router)
app.include_router(modules.router)

# Video files. check_dir=False so the app still starts if the folder is missing.
MEDIA_DIR = Path(__file__).resolve().parents[1] / "content" / "media"
app.mount("/media", StaticFiles(directory=MEDIA_DIR, check_dir=False), name="media")


@app.get("/health")
def health():
    return {"status": "ok"}
