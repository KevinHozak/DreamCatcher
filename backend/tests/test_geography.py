from datetime import date, timedelta

from core.geography import region_pass, trip_regions
from core.group_preview import distance


def test_visitor_center_requires_agreement_on_consecutive_days():
    day = date(2020, 6, 2)
    rows = [{"venue": "North Visitor Center"}]
    tomorrow = day + timedelta(days=1)
    assert trip_regions({day: rows, tomorrow: rows}) == {day: "North", tomorrow: "North"}
    assert not trip_regions({day: rows, tomorrow: rows + [{"venue": "South遊客中心"}]})
    assert not trip_regions({day: rows, day + timedelta(days=2): rows})


def run(rows, labels=("Hill Scenic Area", "Hill Trail", "Hill Park")):
    groups, positions = [], {}
    for i, (day, offset, count) in enumerate(rows):
        files = [dict(url=(i, j), time="12:00:00") for j in range(count)]
        positions.update({f["url"]: (24 + offset, 120) for f in files})
        groups.append(dict(day=f"2020-06-{day:02}", files=files, basis="GPS", name="Play"))
    region_pass(groups, positions, [(name, 24, 120) for name in labels], distance)
    return [g["name"] for g in groups]


def test_short_sequence_inherits_original_group_in_either_order():
    rows = [(2, 0, 4), (2, .02, 1)]
    assert run(rows) == run(rows[::-1]) == ["Hill", "Hill"]


def test_outer_region_requires_nearby_stop_and_cannot_chain():
    assert run([(2, 0, 4), (3, .035, 2)]) == ["Hill", "Play"]
    assert run([(2, 0, 4), (3, .035, 2), (3, .01, 2), (4, .05, 2)]) == [
        "Hill", "Hill", "Hill", "Play"]


def test_competing_and_weak_map_labels():
    assert run([(2, 0, 4)], ["Hill Scenic Area"]) == ["Play"]
    assert run([(2, 0, 4)], ["青山湖碼頭", "青山湖步道", "青山湖公園"]) == ["青山湖"]
    assert run([(2, 0, 4)], [n + suffix for n in ("Hill", "Cliff")
                             for suffix in (" Scenic Area", " Trail", " Park")]) == ["Play"]
