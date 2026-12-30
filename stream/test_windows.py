from windows import Minutes

def collect(m, readings, well="A"):
    out = []
    for s, v in readings:
        m.add(well, s, v); out += m.ready(well)
    return out + list(m.finish(well))

READINGS = [(s, float(s % 7)) for s in range(600)]

def test_order_and_repeats_do_not_change_the_result():
    mixed = sorted(READINGS + READINGS[::50], key=lambda x: x[0] + (x[0] * 37) % 90)     # up to 90 seconds late, some twice
    assert sorted(collect(Minutes(), mixed)) == collect(Minutes(), READINGS)

def test_a_reading_after_the_waiting_time_is_reported_as_late():
    m = Minutes(allowed_delay=120); collect(m, READINGS)
    assert m.add("A", 30, 1.0) == "late"

def test_one_silent_well_does_not_block_another():
    m = Minutes(); m.add("B", 0, 1.0)
    assert len(collect(m, READINGS)) == 10
