from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import auth, orders
from app.db import create_tables
from app.logs import log_request


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(lifespan=lifespan)
app.middleware("http")(log_request)
app.include_router(auth.router)
app.include_router(orders.router)


@app.get("/health")
def health():
    return {"status": "ok"}
