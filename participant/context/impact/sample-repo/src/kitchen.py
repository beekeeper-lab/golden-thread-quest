"""Tell the kitchen where a booking sits. Made up."""
# @implements REQ-9


def line_for_kitchen(booking, table):
    return "Table %d: %s" % (table, booking["name"])
