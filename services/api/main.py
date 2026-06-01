from contextlib import asynccontextmanager
from fastapi import FastAPI
from routes.products import router as products_router
from routes.watchlist import router as watchlist_router
from routes.coupons import router as coupons_router
from routes.alerts import router as alerts_router
from routes.stats import router as stats_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Scheduler starts here in Phase 5
    yield


app = FastAPI(title="PriceIntel API", lifespan=lifespan)

app.include_router(products_router)
app.include_router(watchlist_router)
app.include_router(coupons_router)
app.include_router(alerts_router)
app.include_router(stats_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
