"""SmartPark HTTP API. Start with: uvicorn main:app --reload"""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import database
from models import OccupancyEvent, OccupancyResult, OccupancyUpdate, ParkingSpace


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.initialize()
    yield


app = FastAPI(title="SmartPark API", version="0.1.0", lifespan=lifespan)
# Local development only: replace with specific origins for deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/spaces", response_model=list[ParkingSpace])
def spaces():
    return database.list_spaces()


@app.get("/spaces/{space_id}", response_model=ParkingSpace)
def space(space_id: int):
    result = database.get_space(space_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Parking space not found")
    return result


@app.post("/spaces/{space_id}/occupancy", response_model=OccupancyResult)
def update_occupancy(space_id: int, update: OccupancyUpdate):
    result, changed = database.set_occupancy(space_id, update.is_occupied)
    if result is None:
        raise HTTPException(status_code=404, detail="Parking space not found")
    return {"space": result, "changed": changed}


@app.get("/spaces/{space_id}/history", response_model=list[OccupancyEvent])
def history(space_id: int, limit: int = Query(default=100, ge=1, le=1000)):
    if database.get_space(space_id) is None:
        raise HTTPException(status_code=404, detail="Parking space not found")
    return database.get_history(space_id, limit)


# Serve the minimal frontend from the same origin as the API.
app.mount("/dashboard", StaticFiles(directory=Path(__file__).resolve().parent / "frontend", html=True), name="dashboard")

@app.get("/", include_in_schema=False)
def homepage():
    return RedirectResponse(url="/dashboard/")
