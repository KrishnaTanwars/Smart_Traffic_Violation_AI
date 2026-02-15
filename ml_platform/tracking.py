import math
from dataclasses import dataclass, field
from time import time
from typing import Dict, Tuple


@dataclass
class TrackState:
    centroid: Tuple[int, int]
    last_seen: float = field(default_factory=time)
    crossed_speed_line1_at: float | None = None
    crossed_speed_line2_at: float | None = None
    crossed_stop_line: bool = False
    last_violation_ts: Dict[str, float] = field(default_factory=dict)


class CentroidTracker:
    def __init__(self, max_distance: float = 60.0):
        self.max_distance = max_distance
        self.next_id = 1
        self.tracks: Dict[int, TrackState] = {}

    def update(self, detections: list[Tuple[int, int]]) -> Dict[int, Tuple[int, int]]:
        now = time()
        assigned: Dict[int, Tuple[int, int]] = {}

        for det in detections:
            best_track = None
            best_distance = self.max_distance
            for tid, track in self.tracks.items():
                dist = math.dist(det, track.centroid)
                if dist < best_distance:
                    best_distance = dist
                    best_track = tid

            if best_track is None:
                tid = self.next_id
                self.next_id += 1
                self.tracks[tid] = TrackState(centroid=det)
                assigned[tid] = det
            else:
                self.tracks[best_track].centroid = det
                self.tracks[best_track].last_seen = now
                assigned[best_track] = det

        stale_ids = [tid for tid, tr in self.tracks.items() if now - tr.last_seen > 2.0]
        for tid in stale_ids:
            self.tracks.pop(tid, None)

        return assigned

    def state(self, track_id: int) -> TrackState:
        return self.tracks[track_id]
