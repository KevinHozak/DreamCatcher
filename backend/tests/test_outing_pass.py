from core.group_preview import distance
from core.outing_pass import outing_pass


def run(rows):
    groups, positions = [], {}
    for i, (day, hour, lat, venue, basis) in enumerate(rows):
        files = [dict(url=(i, j), time=f"{hour:02}:00:00") for j in range(3)]
        positions.update({f["url"]: (lat, 120) if lat else None for f in files})
        groups.append(dict(day=f"2016-06-{day:02}", name=venue or "Play", venue=venue,
                           basis=basis, files=files))
    outing_pass(groups, positions, distance)
    return [g["name"] for g in groups]


PARK = (2, 15, 24, "Example Riverside Park", "GPS median")


def test_regional_day_and_revisit_in_both_directions():
    assert run([(1, 9, 24.007, None, ""), (1, 13, 24.002, None, ""),
                (2, 12, 24.04, None, ""), PARK, (3, 10, 24.001, None, "")]) == ["Example"] * 5


def test_no_chain_or_competing_names():
    assert run([PARK, (3, 10, 24.002, None, ""), (4, 10, 24.004, None, "")])[-1] == "Play"
    assert run([PARK, (3, 10, 24, None, ""), (4, 10, 24, "Museum", "")])[1] == "Play"


def test_protected_or_missing_sequence_blocks_merge():
    for lat, basis in [(None, ""), (24, "Scheduled event"), (24, "Multi-day trip near Coast"),
                       (24, "Return stop from Coast")]:
        assert run([(2, 13, 24, None, ""), (2, 14, lat, None, basis), PARK])[:2] == ["Play", "Play"]


def test_distance_and_time_limits():
    for hour, lat in [(10, 24), (14, 24.06)]:
        assert run([(2, hour, lat, None, ""), PARK])[0] == "Play"
    assert run([(2, 13, 24.01, None, ""), (2, 14, 24, "Museum", "")])[0] == "Play"
