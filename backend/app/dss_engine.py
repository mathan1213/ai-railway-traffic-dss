"""Algorithm services for the local railway decision-support prototype."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import simpy
import shap
import xgboost as xgb
from ortools.sat.python import cp_model
from sklearn.preprocessing import LabelEncoder


class DssAlgorithmEngine:
    """Runs simulation, prediction, explanation, and action optimization."""

    def __init__(self, project_root: Path, features: List[str], encoders: Dict[str, Any], unknown_token: str):
        self.features = features
        self.encoders = encoders
        self.unknown_token = unknown_token
        self.project_root = project_root
        self.model, self.target_encoder, self.background = self._train_xgboost_model()
        try:
            self.explainer = shap.TreeExplainer(self.model)
            self.explanation_engine = "SHAP TreeExplainer"
        except (TypeError, ValueError):
            self.explainer = shap.Explainer(self.model.predict_proba, self.background)
            self.explanation_engine = "SHAP model-agnostic Explainer"

    def _train_xgboost_model(self):
        data_path = self.project_root / "backend" / "processed" / "train_features.csv"
        data = pd.read_csv(data_path)
        feature_frame = data[self.features].copy()
        for column in ["Type", "From_Station", "To_Station"]:
            encoder = self.encoders[column]
            known_values = set(encoder.classes_)
            feature_frame[column] = feature_frame[column].map(
                lambda value: encoder.transform([value if value in known_values else self.unknown_token])[0]
            )
        target_encoder = LabelEncoder()
        target = target_encoder.fit_transform(data["Risk_Category"].fillna("Unknown").astype(str))
        model = xgb.XGBClassifier(
            n_estimators=80,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="multi:softprob",
            eval_metric="mlogloss",
            num_class=len(target_encoder.classes_),
            random_state=42,
            n_jobs=1,
        )
        model.fit(feature_frame, target)
        return model, target_encoder, feature_frame.sample(min(32, len(feature_frame)), random_state=42)

    def _feature_frame(self, type_value: str, route_position: int, total_stations: int, from_station: str, to_station: str) -> pd.DataFrame:
        row = {
            "Type": type_value,
            "Route_Position": route_position,
            "Total_Stations": total_stations,
            "From_Station": from_station,
            "To_Station": to_station,
        }
        frame = pd.DataFrame([row])[self.features]
        for column in ["Type", "From_Station", "To_Station"]:
            encoder = self.encoders[column]
            known_values = set(encoder.classes_)
            frame[column] = frame[column].map(
                lambda value: encoder.transform([value if value in known_values else self.unknown_token])[0]
            )
        return frame

    def predict_risk(self, type_value: str, route_position: int, total_stations: int, from_station: str, to_station: str) -> Dict[str, Any]:
        features = self._feature_frame(type_value, route_position, total_stations, from_station, to_station)
        probabilities = self.model.predict_proba(features)[0]
        predicted_index = int(self.model.predict(features)[0])
        return {
            "Risk_Category": str(self.target_encoder.inverse_transform([predicted_index])[0]),
            "probabilities": {
                str(label): round(float(probability), 4)
                for label, probability in zip(self.target_encoder.classes_, probabilities)
            },
            "model": "XGBoost",
        }

    def explain_risk(self, type_value: str, route_position: int, total_stations: int, from_station: str, to_station: str) -> List[Dict[str, Any]]:
        features = self._feature_frame(type_value, route_position, total_stations, from_station, to_station)
        shap_values = self.explainer(features)
        predicted_index = int(self.model.predict(features)[0])
        values = shap_values.values
        if values.ndim == 3:
            values = values[0, :, predicted_index]
        else:
            values = values[0]
        return [
            {
                "feature_name": feature_name,
                "contribution": round(float(contribution), 6),
                "feature_value": float(features.iloc[0][feature_name]),
                "meaning": "increases predicted risk" if contribution >= 0 else "reduces predicted risk",
            }
            for feature_name, contribution in sorted(
                zip(self.features, values), key=lambda item: abs(float(item[1])), reverse=True
            )
        ]

    def simulate_movement(self, trains: List[Dict[str, Any]], tracks: List[Dict[str, Any]], horizon_minutes: int = 180) -> Dict[str, Any]:
        environment = simpy.Environment()
        blocks = {track["id"]: simpy.Resource(environment, capacity=1) for track in tracks}
        track_by_pair = {(track["from_station_id"], track["to_station_id"]): track for track in tracks}
        events: List[Dict[str, Any]] = []
        start_time = datetime.now(timezone.utc)

        def movement_process(train: Dict[str, Any]):
            route = train.get("route", [])
            start_index = max(0, int(train.get("route_position", 1)) - 1)
            for from_station, to_station in zip(route[start_index:], route[start_index + 1:]):
                track = track_by_pair.get((from_station, to_station)) or track_by_pair.get((to_station, from_station))
                if not track:
                    continue
                speed = max(float(train.get("current_speed_kmh", 60) or 60), 1.0)
                travel_minutes = max(1.0, track["length_km"] / speed * 60.0)
                with blocks[track["id"]].request() as request:
                    yield request
                    entry_minute = float(environment.now)
                    events.append({
                        "train_number": str(train["train_number"]),
                        "block_id": track["id"],
                        "from_station": from_station,
                        "to_station": to_station,
                        "entry_minute": round(entry_minute, 2),
                        "exit_minute": round(entry_minute + travel_minutes, 2),
                        "entry_time": (start_time + timedelta(minutes=entry_minute)).isoformat(),
                        "exit_time": (start_time + timedelta(minutes=entry_minute + travel_minutes)).isoformat(),
                    })
                    yield environment.timeout(travel_minutes)

        for train in trains:
            environment.process(movement_process(train))
        environment.run(until=horizon_minutes)
        return {
            "engine": "SimPy",
            "simulation_start": start_time.isoformat(),
            "horizon_minutes": horizon_minutes,
            "events": events,
            "conflict_count": sum(
                1 for first in events for second in events
                if first["block_id"] == second["block_id"]
                and first["train_number"] != second["train_number"]
                and first["entry_minute"] < second["exit_minute"]
                and second["entry_minute"] < first["exit_minute"]
            ) // 2,
        }

    def optimize_actions(self, suggestions: List[Dict[str, Any]], conflict_count: int) -> Dict[str, Any]:
        if not suggestions:
            return {"engine": "OR-Tools CP-SAT", "selected_index": None, "scores": []}
        model = cp_model.CpModel()
        selections = [model.new_bool_var(f"action_{index}") for index in range(len(suggestions))]
        model.add(sum(selections) == 1)
        scores = []
        for suggestion in suggestions:
            delay_reduction = int(suggestion.get("delay_reduction", 0))
            expected_delay = int(suggestion.get("expected_delay", 0))
            affected_trains = int(suggestion.get("other_trains_affected", 0))
            score = (delay_reduction * 10) - (expected_delay * 3) - (affected_trains * 5) - (conflict_count * 2)
            scores.append(score)
        model.maximize(sum(selection * score for selection, score in zip(selections, scores)))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 1.0
        status = solver.solve(model)
        selected_index = next((index for index, selection in enumerate(selections) if solver.value(selection)), 0)
        return {
            "engine": "OR-Tools CP-SAT",
            "status": solver.status_name(status),
            "selected_index": selected_index,
            "scores": scores,
            "objective_value": round(solver.objective_value, 2),
        }
