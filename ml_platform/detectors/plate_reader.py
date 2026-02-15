import re
from typing import Tuple


PLATE_PATTERN = re.compile(r"[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{4}")


class PlateReader:
    def __init__(self):
        try:
            import easyocr
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install easyocr to run plate OCR") from exc

        self.reader = easyocr.Reader(["en"], gpu=False)

    @staticmethod
    def _normalize(text: str) -> str:
        compact = re.sub(r"[^A-Za-z0-9]", "", text).upper()
        match = PLATE_PATTERN.search(compact)
        return match.group(0) if match else "UNKNOWN"

    def read(self, frame, bbox: Tuple[int, int, int, int]) -> str:
        x1, y1, x2, y2 = bbox
        roi = frame[max(0, y1):max(y1 + 1, y2), max(0, x1):max(x1 + 1, x2)]
        if roi.size == 0:
            return "UNKNOWN"

        texts = self.reader.readtext(roi, detail=0)
        for text in texts:
            plate = self._normalize(str(text))
            if plate != "UNKNOWN":
                return plate

        return "UNKNOWN"
