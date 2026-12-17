from fastapi import FastAPI

from app.routers import attempts, auth, hr, me, modules, scenarios

app = FastAPI(title="JWR Practice")
app.include_router(auth.router)
app.include_router(attempts.router)
app.include_router(scenarios.router)
app.include_router(hr.router)
app.include_router(me.router)
app.include_router(modules.router)


@app.get("/health")
def health():
    return {"status": "ok"}
