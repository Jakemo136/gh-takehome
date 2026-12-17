from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app import auth, orders
from app.db import create_tables
from app.extractor import MissingApiKey
from app.logs import log_request


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(lifespan=lifespan)
app.middleware("http")(log_request)
app.include_router(auth.router)
app.include_router(orders.router)


@app.exception_handler(MissingApiKey)
def missing_api_key(request: Request, error: MissingApiKey):
    request.state.failure_type = "missing_api_key"
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "ANTHROPIC_API_KEY is missing or blank on the server, so the PDF can't be read "
            "and no Order was saved. Set the key, restart the server and upload again."
        },
    )


@app.get("/health")
def health():
    return {"status": "ok"}
