from fastapi import FastAPI
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Scheduler starts here in Phase 5
    yield

app = FastAPI(title="PriceIntel API", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}
