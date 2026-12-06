import uuid

from fastapi import FastAPI

from app.api.lifespan import lifespan
from app.api.routers.query_router import query_router
from app.core.context import request_id_contextvar

app = FastAPI(lifespan=lifespan)

app.include_router(query_router)


@app.middleware("http")
async def add_process_time_header(request, call_next):
    request_id = uuid.uuid4()
    token = request_id_contextvar.set(str(request_id))
    try:
        response = await call_next(request)
        return response
    finally:
        request_id_contextvar.reset(token)
