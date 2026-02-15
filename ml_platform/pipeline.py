import uuid
from time import time

import cv2

from ml_platform.config import PipelineConfig
from ml_platform.detectors import PlateReader, SeatBeltDetector, SignalDetector, VehicleDetector
from ml_platform.models import Detection, ViolationCase
from ml_platform.rules import calculate_speed_kmh, is_redlight_violation
from ml_platform.storage import ViolationCaseStore, save_evidence_image
from ml_platform.tracking import CentroidTracker


class ViolationPipeline:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.vehicle_detector = VehicleDetector(config.vehicle_model, config.vehicle_confidence)
        self.plate_reader = PlateReader()
        self.signal_detector = SignalDetector(config.signal_roi)
        self.seatbelt_detector = SeatBeltDetector(config.seatbelt_model)

        self.tracker = CentroidTracker()
        self.case_store = ViolationCaseStore(config.sqlite_path)

    def _can_emit(self, track_state, violation_type: str, now_ts: float) -> bool:
        last = track_state.last_violation_ts.get(violation_type)
        if last is not None and now_ts - last < self.config.case_cooldown_sec:
            return False
        track_state.last_violation_ts[violation_type] = now_ts
        return True

    @staticmethod
    def _centroid(bbox):
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    def process_frame(self, frame):
        signal_state = self.signal_detector.get_state(frame)
        now_ts = time()
        cases = []

        raw_detections = self.vehicle_detector.detect(frame)
        centroids = [self._centroid(b) for b, _lbl, _conf in raw_detections]
        previous_centroids = {tid: tr.centroid for tid, tr in self.tracker.tracks.items()}
        assigned = self.tracker.update(centroids)

        used_indexes = set()

        for track_id, (cx, cy) in assigned.items():
            chosen_idx = None
            for idx, (bbox, label, conf) in enumerate(raw_detections):
                if idx in used_indexes:
                    continue
                dcx, dcy = self._centroid(bbox)
                if abs(dcx - cx) <= 1 and abs(dcy - cy) <= 1:
                    chosen_idx = idx
                    break

            if chosen_idx is None:
                continue

            used_indexes.add(chosen_idx)
            bbox, label, conf = raw_detections[chosen_idx]
            prev_y = previous_centroids.get(track_id, (cx, cy))[1]
            track_state = self.tracker.state(track_id)

            plate = self.plate_reader.read(frame, bbox)
            detection = Detection(track_id=track_id, bbox=bbox, label=label, confidence=conf, plate_number=plate)

            if track_state.crossed_speed_line1_at is None and prev_y < self.config.speed_line1_y <= cy:
                track_state.crossed_speed_line1_at = now_ts

            if (
                track_state.crossed_speed_line1_at is not None
                and track_state.crossed_speed_line2_at is None
                and prev_y < self.config.speed_line2_y <= cy
            ):
                track_state.crossed_speed_line2_at = now_ts
                speed = calculate_speed_kmh(
                    self.config.line_distance_m,
                    track_state.crossed_speed_line1_at,
                    track_state.crossed_speed_line2_at,
                )
                if speed > self.config.speed_limit_kmh and self._can_emit(track_state, "overspeed", now_ts):
                    cases.append(self._build_case(frame, detection, "overspeed", conf))

            if is_redlight_violation(signal_state, prev_y < self.config.stop_line_y, cy, self.config.stop_line_y):
                if self._can_emit(track_state, "redlight", now_ts):
                    cases.append(self._build_case(frame, detection, "redlight", conf))

            has_seatbelt = self._seatbelt_status(frame, bbox)
            if has_seatbelt is False and self._can_emit(track_state, "seatbelt", now_ts):
                cases.append(self._build_case(frame, detection, "seatbelt", conf))

        return cases, signal_state, len(raw_detections)

    def _seatbelt_status(self, frame, bbox):
        x1, y1, x2, y2 = bbox
        roi = frame[max(0, y1):max(y1 + 1, y2), max(0, x1):max(x1 + 1, x2)]
        if roi.size == 0:
            return None
        return self.seatbelt_detector.has_seatbelt(roi)

    def _build_case(self, frame, detection: Detection, violation_type: str, confidence: float) -> ViolationCase:
        shot_path = save_evidence_image(frame, detection.bbox, violation_type, self.config.evidence_dir)
        case = ViolationCase.create(
            case_id=str(uuid.uuid4()),
            vehicle_no=detection.plate_number,
            violation_type=violation_type,
            confidence=confidence,
            screenshot_path=shot_path,
            location=self.config.location_name,
        )
        self.case_store.save(case)
        return case


def run_live_feed(source: str | int, config: PipelineConfig, display: bool = True, max_frames: int = 0):
    pipeline = ViolationPipeline(config)

    source_val = int(source) if str(source).isdigit() else source
    cap = cv2.VideoCapture(source_val)
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open source: {source}")

    processed = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            cases, signal_state, detection_count = pipeline.process_frame(frame)

            for case in cases:
                print(
                    f"[CASE] {case.case_id} | {case.violation_type} | {case.vehicle_no} | "
                    f"{case.timestamp} | proof={case.screenshot_path}"
                )

            if processed % 30 == 0:
                print(f"[INFO] frame={processed} signal={signal_state} vehicles={detection_count} new_cases={len(cases)}")

            if display:
                _overlay(frame, config, signal_state)
                cv2.imshow("Traffic Violation Monitor", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            processed += 1
            if max_frames > 0 and processed >= max_frames:
                break
    finally:
        cap.release()
        if display:
            cv2.destroyAllWindows()


def _overlay(frame, config: PipelineConfig, signal_state: str):
    h, w = frame.shape[:2]
    cv2.line(frame, (0, config.stop_line_y), (w, config.stop_line_y), (0, 0, 255), 2)
    cv2.line(frame, (0, config.speed_line1_y), (w, config.speed_line1_y), (255, 200, 0), 1)
    cv2.line(frame, (0, config.speed_line2_y), (w, config.speed_line2_y), (255, 200, 0), 1)
    cv2.putText(frame, f"Signal: {signal_state}", (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
