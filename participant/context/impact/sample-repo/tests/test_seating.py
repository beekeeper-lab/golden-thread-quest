"""Made up."""
# @verifies REQ-7, REQ-8
from src import seating


def test_a_booking_gets_one_table():
    assert seating.table_for({"guests": 4}, [12, 14]) == 12
