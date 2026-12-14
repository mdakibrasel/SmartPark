"""HTTP request/response contracts."""
from pydantic import BaseModel, ConfigDict


class OccupancyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    is_occupied: bool


class ParkingSpace(BaseModel):
    id: int
    name: str
    sensor_id: str
    is_occupied: bool
    updated_at: str


class OccupancyResult(BaseModel):
    space: ParkingSpace
    changed: bool


class OccupancyEvent(BaseModel):
    id: int
    space_id: int
    is_occupied: bool
    recorded_at: str
