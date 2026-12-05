"""Made up."""
# @verifies REQ-12
from src import hours


def test_closed_on_monday():
    assert not hours.is_open(19, "Monday")
