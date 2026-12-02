from fastapi import FastAPI

app = FastAPI(title="JWR Practice")


@app.get("/health")
def health():
    return {"status": "ok"}