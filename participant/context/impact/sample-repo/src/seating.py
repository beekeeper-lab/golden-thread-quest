"""Give a booking its table. Made up."""
# @implements REQ-7

SEATS_AT_A_TABLE = 6


def table_for(booking, free_tables):
    if booking["guests"] > SEATS_AT_A_TABLE:
        raise ValueError("no table is large enough")
    return free_tables[0]
