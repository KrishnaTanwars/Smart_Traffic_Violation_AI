def is_redlight_violation(signal_state: str, previously_above_line: bool, current_y: int, stop_line_y: int) -> bool:
    crossed = previously_above_line and current_y >= stop_line_y
    return signal_state == "red" and crossed
