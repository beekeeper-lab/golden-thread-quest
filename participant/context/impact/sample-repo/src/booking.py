"""Save a booking. Made up."""
# @implements REQ-1, REQ-3

MAX_GUESTS = 6


def save(name, date, guests):
    if not name or not date:
        raise ValueError("a booking needs a name and a date")
    if guests > MAX_GUESTS:
        raise ValueError("too many guests for one booking")
    return {"name": name, "date": date, "guests": guests}
