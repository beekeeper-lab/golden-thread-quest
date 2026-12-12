"""Opening hours. Made up."""
# @implements REQ-12

OPEN, CLOSE = 17, 22


def is_open(hour, weekday):
    return weekday != "Monday" and OPEN <= hour < CLOSE
