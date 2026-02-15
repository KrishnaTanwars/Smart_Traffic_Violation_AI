from typing import List, Tuple


class VehicleDetector:
    VEHICLE_CLASS_IDS = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

    def __init__(self, model_path: str, confidence: float = 0.15):
        try:
            from ultralytics import YOLO
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install ultralytics to run vehicle detection") from exc

        self.model = YOLO(model_path)
        self.confidence = confidence

    def detect(self, frame) -> List[Tuple[Tuple[int, int, int, int], str, float]]:
        results = self.model.predict(frame, verbose=False, conf=self.confidence)
        output: List[Tuple[Tuple[int, int, int, int], str, float]] = []

        if not results:
            return output

        for box in results[0].boxes:
            class_id = int(box.cls.item())
            if class_id not in self.VEHICLE_CLASS_IDS:
                continue

            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
            label = self.VEHICLE_CLASS_IDS[class_id]
            confidence = float(box.conf.item())
            output.append(((x1, y1, x2, y2), label, confidence))

        return output
