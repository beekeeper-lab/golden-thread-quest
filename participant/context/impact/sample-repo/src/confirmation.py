"""The email sent when a booking is saved. Made up."""

TEXT = """Thank you, {name}. Your table is booked for {date}.
We can seat up to 6 guests on one booking. For a larger party, please telephone."""


def email_for(booking):
    return TEXT.format(name=booking["name"], date=booking["date"])
