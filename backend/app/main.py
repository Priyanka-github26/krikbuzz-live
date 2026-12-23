
import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from app.routes import matches, auth
from app.routes.matches import websocket_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    simulator_task = asyncio.create_task(matches.run_simulator())

    yield

    simulator_task.cancel()
    with suppress(asyncio.CancelledError):
        await simulator_task


app = FastAPI(
    title="Krikbuzz Live API",
    description="Real-time cricket match centre",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


app.include_router(matches.router)
app.include_router(auth.router)
app.include_router(websocket_router)
