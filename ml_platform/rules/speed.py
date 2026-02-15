def calculate_speed_kmh(line_distance_m: float, t1: float, t2: float) -> float:
    dt = t2 - t1
    if dt <= 0:
        return 0.0
    return (line_distance_m / dt) * 3.6
