import base64
import binascii
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from ml_platform.config import load_config
from ml_platform.pipeline import ViolationPipeline
from ml_platform.storage import ViolationCaseStore


def _decode_data_url(image_data: str):
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]
    try:
        binary = base64.b64decode(image_data, validate=True)
    except (binascii.Error, ValueError):
        return None
    arr = np.frombuffer(binary, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def _serialize_case(case_obj_or_dict: Any):
    if hasattr(case_obj_or_dict, "to_dict"):
        case = case_obj_or_dict.to_dict()
    else:
        case = dict(case_obj_or_dict)

    screenshot_path = case.get("screenshot_path", "")
    filename = Path(screenshot_path).name if screenshot_path else ""
    case["screenshot_url"] = f"/api/evidence/{filename}" if filename else ""
    return case


def _challan_amount_inr(violation_type: str) -> int:
    if violation_type == "redlight":
        return 1000
    if violation_type == "overspeed":
        return 1500
    if violation_type == "seatbelt":
        return 500
    return 1000


class PipelineRuntime:
    def __init__(self, config):
        self.config = config
        self.pipeline = None
        self.init_error = ""
        self.process_lock = threading.Lock()

    def get_pipeline(self):
        if self.pipeline is not None:
            return self.pipeline
        if self.init_error:
            raise RuntimeError(self.init_error)
        try:
            self.pipeline = ViolationPipeline(self.config)
            return self.pipeline
        except Exception as exc:  # pragma: no cover
            self.init_error = str(exc)
            raise RuntimeError(self.init_error) from exc

    def warmup(self):
        self.get_pipeline()


def create_app():
    config_path = os.getenv("ML_CONFIG_PATH", "ml_platform/sample_config.yaml")
    config = load_config(config_path if Path(config_path).exists() else None)

    evidence_override = os.getenv("ML_EVIDENCE_DIR")
    if evidence_override:
        config.evidence_dir = evidence_override
    db_override = os.getenv("ML_DB_PATH")
    if db_override:
        config.sqlite_path = db_override

    Path(config.evidence_dir).mkdir(parents=True, exist_ok=True)
    Path(config.sqlite_path).parent.mkdir(parents=True, exist_ok=True)

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    runtime = PipelineRuntime(config)
    case_store = ViolationCaseStore(config.sqlite_path)
    if os.getenv("ML_EAGER_INIT", "1") not in {"0", "false", "False"}:
        try:
            runtime.warmup()
        except RuntimeError:
            pass

    @app.get("/api/health")
    def health():
        if runtime.pipeline is not None:
            pipeline_state = "ready"
        elif runtime.init_error:
            pipeline_state = "error"
        else:
            pipeline_state = "uninitialized"
        return jsonify(
            {
                "status": "ok",
                "service": "ml-platform-api",
                "pipeline": pipeline_state,
                "error": runtime.init_error,
            }
        )

    @app.post("/api/analyze-frame")
    def analyze_frame():
        payload = request.get_json(silent=True) or {}
        image_data = payload.get("image")
        if not image_data:
            return jsonify({"message": "image is required"}), 400

        frame = _decode_data_url(image_data)
        if frame is None:
            return jsonify({"message": "invalid image payload"}), 400

        try:
            pipeline = runtime.get_pipeline()
        except RuntimeError as exc:
            return jsonify({"message": "pipeline initialization failed", "error": str(exc)}), 500

        with runtime.process_lock:
            cases, signal_state, vehicle_count = pipeline.process_frame(frame)

        serialized_cases = [_serialize_case(case) for case in cases]
        return jsonify(
            {
                "signal_state": signal_state,
                "vehicle_count": vehicle_count,
                "new_cases": serialized_cases,
                "new_case_count": len(serialized_cases),
            }
        )

    @app.get("/api/cases")
    def list_cases():
        limit = request.args.get("limit", default=20, type=int)
        limit = max(1, min(limit, 200))

        with runtime.process_lock:
            cases = case_store.list_recent(limit)
        serialized_cases = [_serialize_case(case) for case in cases]
        return jsonify({"cases": serialized_cases, "count": len(serialized_cases)})

    @app.get("/api/evidence/<path:filename>")
    def get_evidence(filename):
        return send_from_directory(config.evidence_dir, filename)

    @app.get("/api/challan/<case_id>")
    def get_challan(case_id):
        case = case_store.get_case(case_id)
        if case is None:
            return jsonify({"message": "case not found"}), 404

        serialized = _serialize_case(case)
        challan = {
            "challan_id": f"CH-{case_id[:8].upper()}",
            "case_id": case["case_id"],
            "vehicle_no": case["vehicle_no"],
            "violation_type": case["violation_type"],
            "amount_inr": _challan_amount_inr(case["violation_type"]),
            "status": "issued",
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "evidence_url": serialized.get("screenshot_url", ""),
            "location": case["location"],
            "violation_time": case["timestamp"],
        }
        return jsonify(challan)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
