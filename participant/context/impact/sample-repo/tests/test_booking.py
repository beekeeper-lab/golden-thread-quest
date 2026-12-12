"""Made up."""
# @verifies REQ-3
from src import booking


def test_a_party_at_the_limit_is_saved():
    assert booking.save("Ana", "2031-05-02", booking.MAX_GUESTS)["guests"] == booking.MAX_GUESTS


def test_a_party_over_the_limit_is_refused():
    try:
        booking.save("Ana", "2031-05-02", booking.MAX_GUESTS + 1)
    except ValueError:
        return
    raise AssertionError("a party over the limit was saved")
