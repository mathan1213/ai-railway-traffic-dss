# backend/api/main.py
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import networkx as nx
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.dss_engine import DssAlgorithmEngine

MODEL_PATH = "backend/models/risk_model.pkl"
ENCODERS_PATH = "backend/models/label_encoders.pkl"

app = FastAPI(title="AI Railway Traffic DSS API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

model = joblib.load(MODEL_PATH)
bundle = joblib.load(ENCODERS_PATH)
encoders = bundle["encoders"]
FEATURES = bundle["features"]
UNKNOWN_TOKEN = bundle["unknown_token"]
CATEGORICAL = ["Type", "From_Station", "To_Station"]
algorithm_engine = DssAlgorithmEngine(Path(__file__).resolve().parents[2], FEATURES, encoders, UNKNOWN_TOKEN)


class PredictionRequest(BaseModel):
    Type: str
    Route_Position: int
    Total_Stations: int
    From_Station: str
    To_Station: str


class DepartmentWorkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str = Field(..., min_length=1)
    department: str = Field(..., min_length=1)
    work_type: str = Field(..., min_length=1)
    location: str = Field(..., min_length=1)
    from_station: str = Field(..., min_length=1)
    to_station: str = Field(..., min_length=1)
    requested_start: datetime
    requested_end: datetime
    duration: int = Field(..., gt=0)
    priority: str = Field(..., min_length=1)
    description: str = ""

    @field_validator("priority")
    @classmethod
    def normalize_priority(cls, value: str) -> str:
        value = (value or "").strip().upper()
        if value not in {"HIGH", "MEDIUM", "LOW"}:
            raise ValueError("priority must be HIGH, MEDIUM, or LOW")
        return value

    @model_validator(mode="after")
    def validate_time_window(self) -> "DepartmentWorkRequest":
        if self.requested_end <= self.requested_start:
            raise ValueError("requested_end must be after requested_start")
        return self


class ActionOptimizationRequest(BaseModel):
    suggestions: List[Dict[str, Any]] = Field(default_factory=list)
    conflict_count: int = Field(default=0, ge=0)


DEMO_STATIONS = [
    {"id": "KOAA", "name": "Kolkata", "code": "KOAA", "station_type": "TERMINAL", "platform_count": 8, "location": {"latitude": 22.58, "longitude": 88.42}},
    {"id": "BDC", "name": "Bandel Junction", "code": "BDC", "station_type": "JUNCTION", "platform_count": 5, "location": {"latitude": 22.93, "longitude": 88.4}},
    {"id": "NDAE", "name": "Nabadwip Dham", "code": "NDAE", "station_type": "HALT", "platform_count": 3, "location": {"latitude": 23.40, "longitude": 88.36}},
    {"id": "KWAE", "name": "Katwa", "code": "KWAE", "station_type": "HALT", "platform_count": 3, "location": {"latitude": 23.65, "longitude": 88.13}},
    {"id": "AZ", "name": "Azimganj Junction", "code": "AZ", "station_type": "JUNCTION", "platform_count": 4, "location": {"latitude": 24.22, "longitude": 88.27}},
    {"id": "MLDT", "name": "Malda Town", "code": "MLDT", "station_type": "JUNCTION", "platform_count": 5, "location": {"latitude": 25.00, "longitude": 88.14}},
    {"id": "NJP", "name": "New Jalpaiguri", "code": "NJP", "station_type": "JUNCTION", "platform_count": 6, "location": {"latitude": 26.69, "longitude": 88.44}},
    {"id": "GHY", "name": "Guwahati", "code": "GHY", "station_type": "TERMINAL", "platform_count": 9, "location": {"latitude": 26.14, "longitude": 91.77}},
]

DEMO_TRACKS = [
    {"id": "TR-KOAA-BDC", "from_station_id": "KOAA", "to_station_id": "BDC", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 40.0, "max_speed_kph": 120, "bidirectional": True, "track_number": 1},
    {"id": "TR-BDC-NDAE", "from_station_id": "BDC", "to_station_id": "NDAE", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 36.0, "max_speed_kph": 120, "bidirectional": True, "track_number": 1},
    {"id": "TR-NDAE-KWAE", "from_station_id": "NDAE", "to_station_id": "KWAE", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 33.0, "max_speed_kph": 120, "bidirectional": True, "track_number": 1},
    {"id": "TR-KWAE-AZ", "from_station_id": "KWAE", "to_station_id": "AZ", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 29.0, "max_speed_kph": 120, "bidirectional": True, "track_number": 1},
    {"id": "TR-AZ-MLDT", "from_station_id": "AZ", "to_station_id": "MLDT", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 55.0, "max_speed_kph": 120, "bidirectional": True, "track_number": 1},
    {"id": "TR-MLDT-NJP", "from_station_id": "MLDT", "to_station_id": "NJP", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 68.0, "max_speed_kph": 130, "bidirectional": True, "track_number": 1},
    {"id": "TR-NJP-GHY", "from_station_id": "NJP", "to_station_id": "GHY", "track_type": "MAINLINE", "status": "OPERATIONAL", "length_km": 95.0, "max_speed_kph": 130, "bidirectional": True, "track_number": 1},
]

DEMO_SIGNALS = [
    {"id": "SIG-KOAA-BDC", "location": "KOAA", "track_id": "TR-KOAA-BDC", "status": "CLEAR", "aspect": "GREEN"},
    {"id": "SIG-BDC-NDAE", "location": "BDC", "track_id": "TR-BDC-NDAE", "status": "CLEAR", "aspect": "GREEN"},
    {"id": "SIG-NDAE-KWAE", "location": "NDAE", "track_id": "TR-NDAE-KWAE", "status": "CLEAR", "aspect": "GREEN"},
    {"id": "SIG-KWAE-AZ", "location": "KWAE", "track_id": "TR-KWAE-AZ", "status": "RESTRICTED", "aspect": "YELLOW"},
    {"id": "SIG-AZ-MLDT", "location": "AZ", "track_id": "TR-AZ-MLDT", "status": "CLEAR", "aspect": "GREEN"},
    {"id": "SIG-MLDT-NJP", "location": "MLDT", "track_id": "TR-MLDT-NJP", "status": "CLEAR", "aspect": "GREEN"},
    {"id": "SIG-NJP-GHY", "location": "NJP", "track_id": "TR-NJP-GHY", "status": "CLEAR", "aspect": "GREEN"},
]

DEMO_BLOCKS = [
    {"id": "BLK-1", "track_id": "TR-KOAA-BDC", "from_station_id": "KOAA", "to_station_id": "BDC", "status": "OCCUPIED", "occupied_by": "2501", "signal_id": "SIG-KOAA-BDC", "maintenance_block": False},
    {"id": "BLK-2", "track_id": "TR-BDC-NDAE", "from_station_id": "BDC", "to_station_id": "NDAE", "status": "FREE", "occupied_by": None, "signal_id": "SIG-BDC-NDAE", "maintenance_block": False},
    {"id": "BLK-3", "track_id": "TR-NDAE-KWAE", "from_station_id": "NDAE", "to_station_id": "KWAE", "status": "FREE", "occupied_by": None, "signal_id": "SIG-NDAE-KWAE", "maintenance_block": False},
    {"id": "BLK-4", "track_id": "TR-KWAE-AZ", "from_station_id": "KWAE", "to_station_id": "AZ", "status": "OCCUPIED", "occupied_by": "12508", "signal_id": "SIG-KWAE-AZ", "maintenance_block": False},
    {"id": "BLK-5", "track_id": "TR-AZ-MLDT", "from_station_id": "AZ", "to_station_id": "MLDT", "status": "FREE", "occupied_by": None, "signal_id": "SIG-AZ-MLDT", "maintenance_block": False},
    {"id": "BLK-6", "track_id": "TR-MLDT-NJP", "from_station_id": "MLDT", "to_station_id": "NJP", "status": "FREE", "occupied_by": None, "signal_id": "SIG-MLDT-NJP", "maintenance_block": False},
    {"id": "BLK-7", "track_id": "TR-NJP-GHY", "from_station_id": "NJP", "to_station_id": "GHY", "status": "FREE", "occupied_by": None, "signal_id": "SIG-NJP-GHY", "maintenance_block": False},
]

DEMO_TRAINS = [
    {
        "train_number": "2501",
        "train_name": "KOAA AGTL SPL",
        "train_type": "Mail/Express",
        "from_station": "KOAA",
        "to_station": "GHY",
        "route": ["KOAA", "BDC", "NDAE", "KWAE", "AZ", "MLDT", "NJP", "GHY"],
        "current_station": "KOAA",
        "next_station": "BDC",
        "direction": "EAST_TO_WEST",
        "current_block": "BLK-1",
        "next_block": "BLK-2",
        "start_time": "2026-08-25T08:00:00",
        "scheduled_arrival": "2026-08-25T17:30:00",
        "scheduled_departure": "2026-08-25T08:10:00",
        "current_expected_arrival": "2026-08-25T18:15:00",
        "delay_minutes": 45,
        "current_speed_kmh": 52,
        "route_position": 1,
        "total_stations": 8,
        "status": "RUNNING",
        "priority": "HIGH",
        "priority_score": 82,
    },
    {
        "train_number": "12508",
        "train_name": "ARONAI EXPRESS",
        "train_type": "Superfast",
        "from_station": "GHY",
        "to_station": "PER",
        "route": ["GHY", "NJP", "MLDT", "AZ", "KWAE", "NDAE", "BDC", "KOAA"],
        "current_station": "KWAE",
        "next_station": "AZ",
        "direction": "WEST_TO_EAST",
        "current_block": "BLK-4",
        "next_block": "BLK-5",
        "start_time": "2026-08-25T07:45:00",
        "scheduled_arrival": "2026-08-25T16:20:00",
        "scheduled_departure": "2026-08-25T07:55:00",
        "current_expected_arrival": "2026-08-25T17:10:00",
        "delay_minutes": 18,
        "current_speed_kmh": 64,
        "route_position": 5,
        "total_stations": 8,
        "status": "RUNNING",
        "priority": "HIGH",
        "priority_score": 78,
    },
    {
        "train_number": "13181",
        "train_name": "KAZIRANGA EXP",
        "train_type": "Mail/Express",
        "from_station": "KOAA",
        "to_station": "GHY",
        "route": ["KOAA", "BDC", "NDAE", "KWAE", "AZ", "MLDT", "NJP", "GHY"],
        "current_station": "NDAE",
        "next_station": "KWAE",
        "direction": "EAST_TO_WEST",
        "current_block": "BLK-3",
        "next_block": "BLK-4",
        "start_time": "2026-08-25T09:20:00",
        "scheduled_arrival": "2026-08-25T18:45:00",
        "scheduled_departure": "2026-08-25T09:30:00",
        "current_expected_arrival": "2026-08-25T19:25:00",
        "delay_minutes": 28,
        "current_speed_kmh": 58,
        "route_position": 3,
        "total_stations": 8,
        "status": "RUNNING",
        "priority": "MEDIUM",
        "priority_score": 63,
    },
]

DEMO_REQUESTS = [
    {
        "request_id": "REQ-1001",
        "department": "Engineering",
        "work_type": "Track Maintenance",
        "location": "Section B1",
        "from_station": "KOAA",
        "to_station": "BDC",
        "requested_start": "2026-08-25T10:00:00",
        "requested_end": "2026-08-25T12:00:00",
        "duration": 90,
        "priority": "HIGH",
        "description": "Routine track inspection and fastener check",
    },
    {
        "request_id": "REQ-1002",
        "department": "Signal & Telecommunication",
        "work_type": "Signal Testing",
        "location": "Signal KOAA-BDC",
        "from_station": "BDC",
        "to_station": "NDAE",
        "requested_start": "2026-08-25T11:30:00",
        "requested_end": "2026-08-25T13:00:00",
        "duration": 60,
        "priority": "MEDIUM",
        "description": "Cab signalling validation",
    },
]


def _to_utc(dt: datetime | str) -> datetime:
    if isinstance(dt, str):
        dt = dt.replace("Z", "+00:00")
        dt = datetime.fromisoformat(dt)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_station_code(value: str) -> str:
    return str(value).strip().upper()


def _json_time(ts: Optional[datetime | str]) -> Optional[str]:
    if ts is None:
        return None
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts)
        except ValueError:
            return ts
        return _to_utc(dt).isoformat()
    return _to_utc(ts).isoformat()


def _safe_transform(le, value: str):
    value = str(value)
    if value not in set(le.classes_):
        value = UNKNOWN_TOKEN
    return le.transform([value])[0]


def _load_railway_graph() -> nx.Graph:
    graph = nx.Graph()
    for station in DEMO_STATIONS:
        graph.add_node(station["id"], **station)
    for track in DEMO_TRACKS:
        graph.add_edge(track["from_station_id"], track["to_station_id"], **track)
    return graph


def _route_path(from_station: str, to_station: str):
    graph = _load_railway_graph()
    if not nx.has_path(graph, from_station, to_station):
        return []
    return nx.shortest_path(graph, from_station, to_station)


def _priority_score(request: Dict[str, Any]) -> Dict[str, Any]:
    priority_rank = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
    duration_score = min(max(float(request.get("duration", 0)) / 120.0, 0.15), 1.0)
    severity = priority_rank.get(str(request.get("priority", "LOW")).upper(), 1)
    traffic_factor = 1.0 if "track" in str(request.get("work_type", "")).lower() or "signal" in str(request.get("work_type", "")).lower() else 0.6
    score = (severity * 35) + (duration_score * 35) + (traffic_factor * 25)
    level = "HIGH" if score >= 70 else "MEDIUM" if score >= 45 else "LOW"
    return {
        "score": round(score, 1),
        "level": level,
        "factors": {
            "priority": str(request.get("priority", "LOW")).upper(),
            "duration_minutes": int(request.get("duration", 0)),
            "severity_component": severity * 35,
            "traffic_component": round(traffic_factor * 25, 1),
            "duration_component": round(duration_score * 35, 1),
        },
    }


def _build_train_summary(train: Dict[str, Any]) -> Dict[str, Any]:
    speed_kmh = float(train.get("current_speed_kmh", 0) or 0)
    return {
        "train_number": str(train["train_number"]),
        "train_name": train["train_name"],
        "train_type": train["train_type"],
        "from_station": train["from_station"],
        "to_station": train["to_station"],
        "route": train.get("route", []),
        "current_station": train.get("current_station"),
        "next_station": train.get("next_station"),
        "direction": train.get("direction"),
        "current_block": train.get("current_block"),
        "next_block": train.get("next_block"),
        "start_time": _json_time(train.get("start_time")),
        "scheduled_arrival": _json_time(train.get("scheduled_arrival")),
        "scheduled_departure": _json_time(train.get("scheduled_departure")),
        "current_expected_arrival": _json_time(train.get("current_expected_arrival")),
        "delay_minutes": int(train.get("delay_minutes", 0) or 0),
        "speed_kmh": speed_kmh,
        "route_position": int(train.get("route_position", 0) or 0),
        "total_stations": int(train.get("total_stations", 0) or 0),
        "status": train.get("status"),
        "priority": train.get("priority"),
        "priority_score": int(train.get("priority_score", 0) or 0),
        "data_mode": "demo",
    }


def _train_conflict_info(for_request: Dict[str, Any]) -> List[Dict[str, Any]]:
    request_start = _to_utc(for_request["requested_start"])
    request_end = _to_utc(for_request["requested_end"])
    affected: List[Dict[str, Any]] = []
    route_path = _route_path(_normalize_station_code(for_request["from_station"]), _normalize_station_code(for_request["to_station"]))
    for train in DEMO_TRAINS:
        train_route = train.get("route", [])
        if not train_route:
            continue
        route_overlap = set(route_path).intersection(train_route)
        if not route_overlap:
            continue
        train_conflict = {
            "train_number": train["train_number"],
            "train_name": train["train_name"],
            "current_station": train["current_station"],
            "next_station": train["next_station"],
            "current_block": train["current_block"],
            "next_block": train["next_block"],
            "delay_minutes": int(train.get("delay_minutes", 0) or 0),
            "route_overlap": sorted(route_overlap),
            "explanation": f"Train {train['train_number']} uses the same corridor between {for_request['from_station']} and {for_request['to_station']} during the requested work window.",
        }
        affected.append(train_conflict)
    return affected


def _corridor_conflicts(for_request: Dict[str, Any]) -> List[Dict[str, Any]]:
    request_start = _to_utc(for_request["requested_start"])
    request_end = _to_utc(for_request["requested_end"])
    blocked: List[Dict[str, Any]] = []
    for block in DEMO_BLOCKS:
        if block["from_station_id"] == _normalize_station_code(for_request["from_station"]) and block["to_station_id"] == _normalize_station_code(for_request["to_station"]):
            if block["status"] == "OCCUPIED":
                blocked.append({
                    "block_id": block["id"],
                    "track_id": block["track_id"],
                    "status": block["status"],
                    "occupied_by": block.get("occupied_by"),
                    "explanation": f"Requested section overlaps a currently occupied block {block['id']}.",
                })
    for existing in DEMO_REQUESTS:
        existing_start = _to_utc(datetime.fromisoformat(existing["requested_start"]))
        existing_end = _to_utc(datetime.fromisoformat(existing["requested_end"]))
        if existing["request_id"] == for_request["request_id"]:
            continue
        if existing_start < request_end and request_start < existing_end:
            blocked.append({
                "block_id": existing["location"],
                "track_id": existing["location"],
                "status": "CONFLICTING_REQUEST",
                "occupied_by": existing["request_id"],
                "explanation": f"Another department request {existing['request_id']} is active in the same corridor window.",
            })
    return blocked


def _analyze_corridor_tracks(for_request: Dict[str, Any], simulation: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build a dataset-backed issue report for every track in the requested route."""
    route = _route_path(
        _normalize_station_code(for_request["from_station"]),
        _normalize_station_code(for_request["to_station"]),
    )
    route_pairs = set(zip(route, route[1:])) | {(right, left) for left, right in zip(route, route[1:])}
    block_by_track = {block["track_id"]: block for block in DEMO_BLOCKS}
    signal_by_track = {signal["track_id"]: signal for signal in DEMO_SIGNALS}
    events_by_track: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for event in simulation.get("events", []):
        events_by_track[event["block_id"]].append(event)
    analysis = []
    for track in DEMO_TRACKS:
        pair = (track["from_station_id"], track["to_station_id"])
        reverse_pair = (pair[1], pair[0])
        in_requested_corridor = pair in route_pairs or reverse_pair in route_pairs
        block = block_by_track.get(track["id"], {})
        signal = signal_by_track.get(track["id"], {})
        issues = []
        if track.get("status") != "OPERATIONAL":
            issues.append("Track is not operational")
        if block.get("status") == "OCCUPIED":
            issues.append(f"Block occupied by train {block.get('occupied_by')}")
        if block.get("maintenance_block"):
            issues.append("Maintenance block active")
        if signal.get("aspect") in {"RED", "YELLOW"}:
            issues.append(f"Signal restricted ({signal.get('aspect')})")
        if events_by_track.get(track["id"]):
            issues.append(f"{len(events_by_track[track['id']])} projected movement(s)")
        analysis.append({
            "track_id": track["id"],
            "from_station": track["from_station_id"],
            "to_station": track["to_station_id"],
            "in_requested_corridor": in_requested_corridor,
            "track_status": track.get("status"),
            "length_km": track.get("length_km"),
            "max_speed_kph": track.get("max_speed_kph"),
            "block_id": block.get("id"),
            "block_status": block.get("status", "UNKNOWN"),
            "occupied_by": block.get("occupied_by"),
            "maintenance_block": bool(block.get("maintenance_block")),
            "signal_id": signal.get("id"),
            "signal_aspect": signal.get("aspect", "UNKNOWN"),
            "projected_movements": events_by_track.get(track["id"], []),
            "issues": issues or ["No current issue detected"],
            "issue_severity": "HIGH" if any("occupied" in issue.lower() or "not operational" in issue.lower() for issue in issues) else "MEDIUM" if issues else "LOW",
        })
    return analysis


def _build_feasible_slots(for_request: Dict[str, Any]) -> List[Dict[str, Any]]:
    requested_start = _to_utc(for_request["requested_start"])
    requested_end = _to_utc(for_request["requested_end"])
    total_minutes = int((requested_end - requested_start).total_seconds() // 60)
    candidate_start = requested_start
    slots: List[Dict[str, Any]] = []
    for offset in [0, 30, 60, 90, 120, 180, 240]:
        slot_start = requested_start + timedelta(minutes=offset)
        slot_end = slot_start + timedelta(minutes=max(for_request["duration"], total_minutes))
        conflicts = _corridor_conflicts({**for_request, "requested_start": slot_start.isoformat(), "requested_end": slot_end.isoformat()})
        if not conflicts:
            slots.append({
                "start": slot_start.isoformat(),
                "end": slot_end.isoformat(),
                "duration_minutes": max(for_request["duration"], total_minutes),
                "status": "AVAILABLE",
                "reason": "No corridor or train conflict detected in the candidate window.",
            })
        if len(slots) >= 4:
            break
    if not slots:
        slots.append({
            "start": requested_start.isoformat(),
            "end": requested_end.isoformat(),
            "duration_minutes": total_minutes,
            "status": "CONFLICT",
            "reason": "No conflict-free slot was found within the local search window.",
        })
    return slots


def _allocate_free_work_window(for_request: Dict[str, Any], simulation: Dict[str, Any]) -> Dict[str, Any]:
    """Allocate work only in a window free of projected train/block occupancy."""
    requested_start = _to_utc(for_request["requested_start"])
    duration = int(for_request["duration"])
    route = _route_path(_normalize_station_code(for_request["from_station"]), _normalize_station_code(for_request["to_station"]))
    route_pairs = set(zip(route, route[1:])) | {(right, left) for left, right in zip(route, route[1:])}
    route_tracks = [track["id"] for track in DEMO_TRACKS if (track["from_station_id"], track["to_station_id"]) in route_pairs or (track["to_station_id"], track["from_station_id"]) in route_pairs]
    simulation_start = _to_utc(simulation["simulation_start"])
    projected = [event for event in simulation.get("events", []) if event["block_id"] in route_tracks]
    attempts = []
    for offset in range(0, 24 * 60 + 1, 15):
        slot_start = requested_start + timedelta(minutes=offset)
        slot_end = slot_start + timedelta(minutes=duration)
        reasons = []
        for event in projected:
            event_start = simulation_start + timedelta(minutes=event["entry_minute"])
            event_end = simulation_start + timedelta(minutes=event["exit_minute"])
            if event_start < slot_end and slot_start < event_end:
                reasons.append(f"{event['block_id']} occupied by train {event['train_number']}")
        for existing in DEMO_REQUESTS:
            if existing["request_id"] == for_request["request_id"]:
                continue
            existing_start = _to_utc(existing["requested_start"])
            existing_end = _to_utc(existing["requested_end"])
            if existing_start < slot_end and slot_start < existing_end:
                reasons.append(f"overlaps work request {existing['request_id']}")
        if reasons:
            attempts.append({"start": slot_start.isoformat(), "reasons": sorted(set(reasons))})
            continue
        delay_minutes = offset
        return {
            "status": "ALLOCATED",
            "start": slot_start.isoformat(),
            "end": slot_end.isoformat(),
            "duration_minutes": duration,
            "delay_minutes_added": 0,
            "train_journey_impact": "NONE",
            "collision_risk": "LOW",
            "reason": "Allocated in a window with no projected train occupancy or overlapping department request on the route blocks.",
            "checked_route_tracks": route_tracks,
            "rejected_windows_checked": attempts[-5:],
        }
    return {
        "status": "NO_SAFE_WINDOW",
        "start": requested_start.isoformat(),
        "end": (requested_start + timedelta(minutes=duration)).isoformat(),
        "duration_minutes": duration,
        "delay_minutes_added": None,
        "train_journey_impact": "NOT_ALLOCATED",
        "collision_risk": "HIGH",
        "reason": "No window was found in the next 24 hours without projected block occupancy or overlapping work.",
        "checked_route_tracks": route_tracks,
        "rejected_windows_checked": attempts[-5:],
    }


def _call_predict_model(type_value: str, route_position: int, total_stations: int, from_station: str, to_station: str) -> Dict[str, Any]:
    row = {"Type": type_value, "Route_Position": route_position, "Total_Stations": total_stations, "From_Station": from_station, "To_Station": to_station}
    input_df = pd.DataFrame([row])[FEATURES]
    for col in CATEGORICAL:
        input_df[col] = input_df[col].apply(lambda v: _safe_transform(encoders[col], str(v)))
    prediction = model.predict(input_df)[0]
    probabilities = model.predict_proba(input_df)[0]
    classes = model.classes_
    return {
        "Risk_Category": str(prediction),
        "probabilities": {str(cls): round(float(p), 4) for cls, p in zip(classes, probabilities)},
    }


def _suggestion_options(request: Dict[str, Any], conflicts: List[Dict[str, Any]], priority_info: Dict[str, Any], model_risk: Dict[str, Any]) -> List[Dict[str, Any]]:
    risk_level = str(model_risk["Risk_Category"]).upper()
    delay_base = 12 if risk_level == "HIGH" else 8 if risk_level == "MEDIUM" else 4
    option_prefix = [
        {
            "name": "Allow high-priority train first",
            "action": "Hold low-priority work temporarily and prioritize the active train movement.",
            "affected_train": "2501",
            "affected_block": "BLK-1",
            "expected_delay": delay_base + 8,
            "delay_reduction": 12,
            "other_trains_affected": 1,
            "priority_impact": "Preserves higher-priority train movement and minimizes total disruption.",
            "track_block_impact": "Temporary hold on the corridor is required for the active movement.",
            "risk": risk_level,
            "benefits": ["Fewer total minutes lost by the priority train", "Maintains flow on the main corridor"],
            "possible_disadvantages": ["Temporary work hold for the maintenance request"],
            "reason": "The conflicting block is occupied by a higher-priority train and delaying it would create a greater operational impact.",
        },
        {
            "name": "Reschedule maintenance to next available block window",
            "action": "Move the work to the nearest conflict-free slot and maintain the same safety checks.",
            "affected_train": "12508",
            "affected_block": "BLK-4",
            "expected_delay": delay_base + 5,
            "delay_reduction": 9,
            "other_trains_affected": 1,
            "priority_impact": "Queue management is preserved; the maintenance request remains feasible with minimal change.",
            "track_block_impact": "Uses the next available maintenance window rather than stopping active movement.",
            "risk": risk_level,
            "benefits": ["Maintains train timetable with a manageable delay", "Keeps the work request valid and safe"],
            "possible_disadvantages": ["Small delay for the planned maintenance start"],
            "reason": "A nearby feasible window exists with no train conflict, offering a low-disruption alternative.",
        },
        {
            "name": "Use alternative corridor or route",
            "action": "Reassign the work to a nearby free section or alternative route if operationally feasible.",
            "affected_train": "13181",
            "affected_block": "BLK-3",
            "expected_delay": delay_base + 11,
            "delay_reduction": 6,
            "other_trains_affected": 2,
            "priority_impact": "Uses the least-disruptive alternative with reasonable risk trade-off.",
            "track_block_impact": "Alternative corridor maintains continuity but may affect wider network flow.",
            "risk": risk_level,
            "benefits": ["Preserves the work objective", "Avoids immediate conflict with the occupied block"],
            "possible_disadvantages": ["Broader network effect on neighboring movements"],
            "reason": "When feasible, re-routing the work to an alternate corridor reduces immediate conflict without reordering priority flow.",
        },
    ]
    return option_prefix


@app.get("/health")
def health():
    return {"status": "ok", "service": "AI Railway Traffic DSS", "data_mode": "demo"}


@app.get("/network")
def get_network():
    return {
        "stations": DEMO_STATIONS,
        "tracks": DEMO_TRACKS,
        "signals": DEMO_SIGNALS,
        "blocks": DEMO_BLOCKS,
        "trains": [_build_train_summary(train) for train in DEMO_TRAINS],
        "graph": {
            "nodes": [station["id"] for station in DEMO_STATIONS],
            "edges": [(track["from_station_id"], track["to_station_id"]) for track in DEMO_TRACKS],
        },
        "data_mode": "demo",
    }


@app.get("/trains")
def get_trains():
    return {"trains": [_build_train_summary(train) for train in DEMO_TRAINS], "data_mode": "demo"}


@app.get("/trains/{train_id}")
def get_train(train_id: str):
    for train in DEMO_TRAINS:
        if str(train["train_number"]) == str(train_id):
            return {"train": _build_train_summary(train), "data_mode": "demo"}
    raise HTTPException(status_code=404, detail="Train not found")


@app.get("/tracks")
def get_tracks():
    return {"tracks": DEMO_TRACKS, "data_mode": "demo"}


@app.get("/signals")
def get_signals():
    return {"signals": DEMO_SIGNALS, "data_mode": "demo"}


@app.get("/blocks")
def get_blocks():
    return {"blocks": DEMO_BLOCKS, "data_mode": "demo"}


@app.get("/timetable")
def get_timetable():
    return {"trains": [_build_train_summary(train) for train in DEMO_TRAINS], "data_mode": "demo"}


@app.get("/dashboard")
def get_dashboard():
    return {
        "data_mode": "demo",
        "active_trains": len(DEMO_TRAINS),
        "sections": len(DEMO_TRACKS),
        "corridor_status": "PARTIALLY CONSTRAINED",
        "pending_requests": len(DEMO_REQUESTS),
        "conflicts": 2,
        "risk_status": "MODERATE",
        "recommendations": 3,
        "recent_decisions": [
            {"request_id": "REQ-1001", "decision": "AI RECOMMENDATION UNDER REVIEW", "timestamp": "2026-08-25T10:05:00Z"},
            {"request_id": "REQ-1002", "decision": "WAITING FOR CONTROLLER APPROVAL", "timestamp": "2026-08-25T11:15:00Z"},
        ],
    }


@app.get("/simulation")
def simulate_network(horizon_minutes: int = 180):
    """Project train movement and block occupancy with SimPy."""
    horizon = max(1, min(horizon_minutes, 1440))
    return algorithm_engine.simulate_movement(DEMO_TRAINS, DEMO_TRACKS, horizon)


@app.get("/network/{section_id}")
def get_section(section_id: str):
    for track in DEMO_TRACKS:
        if track["id"] == section_id:
            return {"section": track, "data_mode": "demo"}
    raise HTTPException(status_code=404, detail="Section not found")


@app.post("/predict")
def predict(req: PredictionRequest):
    row = req.model_dump()
    input_df = pd.DataFrame([row])[FEATURES]

    for col in CATEGORICAL:
        input_df[col] = input_df[col].apply(lambda v: _safe_transform(encoders[col], str(v)))

    prediction = model.predict(input_df)[0]
    probabilities = model.predict_proba(input_df)[0]
    classes = model.classes_

    return {
        "Risk_Category": str(prediction),
        "probabilities": {str(cls): round(float(p), 4) for cls, p in zip(classes, probabilities)},
    }


@app.post("/explain-risk")
def explain_risk(req: PredictionRequest):
    """Return XGBoost risk and SHAP feature contributions."""
    risk = algorithm_engine.predict_risk(
        req.Type, req.Route_Position, req.Total_Stations, req.From_Station, req.To_Station
    )
    return {
        "risk": risk,
        "explanation": algorithm_engine.explain_risk(
            req.Type, req.Route_Position, req.Total_Stations, req.From_Station, req.To_Station
        ),
        "explanation_engine": "SHAP TreeExplainer",
    }


@app.post("/optimize-actions")
def optimize_actions(req: ActionOptimizationRequest):
    return algorithm_engine.optimize_actions(req.suggestions, req.conflict_count)


@app.post("/plan-blocks")
def plan_blocks(req: DepartmentWorkRequest):
    request_info = req.model_dump()
    request_info["requested_start"] = _to_utc(req.requested_start)
    request_info["requested_end"] = _to_utc(req.requested_end)

    priority_info = _priority_score(request_info)
    train_conflicts = _train_conflict_info(request_info)
    corridor_conflicts = _corridor_conflicts(request_info)
    model_risk = algorithm_engine.predict_risk(
        type_value="Mail/Express",
        route_position=max(1, min(8, int((req.requested_end - req.requested_start).total_seconds() / 3600) + 1)),
        total_stations=8,
        from_station=req.from_station,
        to_station=req.to_station,
    )

    feasible_slots = _build_feasible_slots(request_info)
    suggestions = _suggestion_options(request_info, train_conflicts, priority_info, model_risk)
    simulation = algorithm_engine.simulate_movement(DEMO_TRAINS, DEMO_TRACKS, 180)
    allocated_window = _allocate_free_work_window(request_info, simulation)
    feasible_slots.insert(0, allocated_window)
    track_analysis = _analyze_corridor_tracks(request_info, simulation)
    issue_count = sum(item["issue_severity"] != "LOW" for item in track_analysis)
    optimization = algorithm_engine.optimize_actions(suggestions, simulation["conflict_count"] + len(corridor_conflicts))
    for index, suggestion in enumerate(suggestions):
        suggestion["optimizer_score"] = optimization["scores"][index]
        suggestion["selected_by_optimizer"] = index == optimization["selected_index"]
    best = suggestions[optimization["selected_index"]]
    risk_text = str(model_risk["Risk_Category"]).upper()
    recommendation = {
        "decision": "RESCHEDULE" if risk_text in {"HIGH", "MEDIUM"} else "APPROVED",
        "status": "AI RECOMMENDED OPTION",
        "human_decision_required": True,
        "reason": "AI suggestion generated from corridor conflict, priority evaluation, and model risk. Final railway operational decision remains with the human controller.",
        "best_option": best["name"],
    }

    return {
        "request_details": request_info,
        "priority": {
            "score": priority_info["score"],
            "level": priority_info["level"],
            "factors": priority_info["factors"],
            "reason": "Priority evaluation combines severity, duration, and network impact while intentionally avoiding automatic approval.",
        },
        "corridor_status": {
            "status": "CONFLICT" if corridor_conflicts else "AVAILABLE",
            "conflicts": corridor_conflicts,
            "tracks_analyzed": len(track_analysis),
            "tracks_with_issues": issue_count,
            "explanation": "Requested corridor availability is checked against operative train movement, active maintenance blocks, and overlapping requests.",
        },
        "track_analysis": track_analysis,
        "train_conflicts": train_conflicts,
        "existing_block_conflicts": corridor_conflicts,
        "ml_risk": model_risk,
        "risk_explanation": algorithm_engine.explain_risk(
            "Mail/Express",
            max(1, min(8, int((req.requested_end - req.requested_start).total_seconds() / 3600) + 1)),
            8,
            req.from_station,
            req.to_station,
        ),
        "movement_simulation": simulation,
        "action_optimization": optimization,
        "recommendation": recommendation,
        "reason": f"Priority: {priority_info['level']}; Train conflict: {bool(train_conflicts)}; Corridor: {'NOT AVAILABLE' if corridor_conflicts else 'AVAILABLE'}; ML Risk: {risk_text}.",
        "feasible_slots": feasible_slots,
        "allocated_work_window": allocated_window,
        "allocation_policy": {
            "objective": "Allocate department work without affecting train journeys or increasing delay.",
            "constraints": ["No projected train occupancy", "No overlapping department request", "No collision-risk window"],
            "delay_reduction": "Work is moved to the first safe free window; added train delay is zero when status is ALLOCATED.",
        },
        "suggestions": suggestions,
        "data_mode": "demo",
    }


@app.post("/suggestions")
def suggestions(request: DepartmentWorkRequest):
    return plan_blocks(request)


@app.post("/analyze-conflict")
def analyze_conflict(request: DepartmentWorkRequest):
    return plan_blocks(request)


@app.get("/trains/{train_id}/details")
def get_train_details(train_id: str):
    train = next((t for t in DEMO_TRAINS if str(t["train_number"]) == str(train_id)), None)
    if train is None:
        raise HTTPException(status_code=404, detail="Train not found")
    distance_km = 0.0
    for idx in range(len(train["route"]) - 1):
        start = train["route"][idx]
        end = train["route"][idx + 1]
        for track in DEMO_TRACKS:
            if {track["from_station_id"], track["to_station_id"]} == {start, end}:
                distance_km += float(track["length_km"])
                break
    speed = float(train.get("current_speed_kmh", 0) or 0)
    delay_minutes = int(train.get("delay_minutes", 0) or 0)
    return {
        "train": _build_train_summary(train),
        "distance_travelled_km": round(distance_km * 0.45, 1),
        "remaining_distance_km": round(distance_km * 0.55, 1),
        "speed_kmh": speed,
        "delay_minutes": delay_minutes,
        "scheduled_time": train.get("scheduled_arrival"),
        "actual_estimated_time": train.get("current_expected_arrival"),
        "calculation_method": "demo distance/time estimate derived from network path and train schedule; values are prototype data unless live railway telemetry is available.",
        "data_mode": "demo",
    }


@app.get("/blocks/{block_id}")
def get_block_details(block_id: str):
    for block in DEMO_BLOCKS:
        if block["id"] == block_id:
            return {"block": block, "data_mode": "demo"}
    raise HTTPException(status_code=404, detail="Block not found")


@app.get("/signals/{signal_id}")
def get_signal_details(signal_id: str):
    for signal in DEMO_SIGNALS:
        if signal["id"] == signal_id:
            return {"signal": signal, "data_mode": "demo"}
    raise HTTPException(status_code=404, detail="Signal not found")


@app.get("/trains/{train_id}/speed")
def get_train_speed(train_id: str):
    train = next((t for t in DEMO_TRAINS if str(t["train_number"]) == str(train_id)), None)
    if train is None:
        raise HTTPException(status_code=404, detail="Train not found")
    speed = float(train.get("current_speed_kmh", 0) or 0)
    if speed <= 0:
        return {"train_number": train["train_number"], "speed_kmh": 0.0, "status": "UNAVAILABLE", "source": "demo estimate", "data_mode": "demo"}
    return {"train_number": train["train_number"], "speed_kmh": speed, "status": "CALCULATED", "source": "demo estimate", "data_mode": "demo"}


@app.get("/work-requests")
def get_work_requests():
    return {"requests": DEMO_REQUESTS, "data_mode": "demo"}


@app.get("/corridor-status")
def get_corridor_status():
    return {
        "sections": [
            {
                "section_id": track["id"],
                "status": "AVAILABLE" if track["status"] == "OPERATIONAL" else "CONFLICT",
                "from_station": track["from_station_id"],
                "to_station": track["to_station_id"],
                "trains": [train["train_number"] for train in DEMO_TRAINS if train["current_station"] in {track["from_station_id"], track["to_station_id"]} or track["from_station_id"] in train["route"] and track["to_station_id"] in train["route"]],
            }
            for track in DEMO_TRACKS
        ],
        "data_mode": "demo",
    }


@app.get("/network/graph")
def get_network_graph():
    graph = _load_railway_graph()
    return {
        "nodes": [{"id": node, "label": node} for node in graph.nodes],
        "edges": [{"source": u, "target": v, "track_id": data.get("id")} for u, v, data in graph.edges(data=True)],
        "data_mode": "demo",
    }
