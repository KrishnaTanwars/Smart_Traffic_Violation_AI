class SeatBeltDetector:
    """
    Optional seat-belt detector.
    If model_path is provided (classification model), it predicts seat-belt usage from vehicle ROI.
    """

    def __init__(self, model_path: str = ""):
        self.model = None
        if model_path:
            try:
                from ultralytics import YOLO
            except ImportError as exc:  # pragma: no cover
                raise RuntimeError("Install ultralytics to run seat-belt classification") from exc
            self.model = YOLO(model_path)

    def has_seatbelt(self, roi) -> bool | None:
        if self.model is None:
            return None

        results = self.model.predict(roi, verbose=False)
        if not results:
            return None

        probs = results[0].probs
        if probs is None:
            return None

        class_id = int(probs.top1)
        class_name = results[0].names.get(class_id, "") if isinstance(results[0].names, dict) else ""
        return "seatbelt" in class_name.lower() and "no" not in class_name.lower()
