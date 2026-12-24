from core.group_preview import distance
from core.trip_pass import regional_places, trip_pass


def sample():
    groups = [dict(day=f"2020-03-{day:02}", name="Activity", basis="Time only",
                   files=[dict(url=i)])
              for i, day in enumerate([1, 2, 3, 4, 5, 5, 5, 7, 8, 9])]
    positions = {i: (24, 121) if i in (0, 1, 2, 5, 8, 9) else (22, 121)
                 for i in range(len(groups))}
    positions[6] = None
    return groups, positions


def test_trip_keeps_day_boundaries_and_excludes_home_missing_and_single_days():
    groups, positions = sample()
    trip_pass(groups, positions, distance, regional_places([("Coast National Park", 22, 121)]))
    assert [(i, g["day"]) for i, g in enumerate(groups) if g["name"] == "Coast"] == [
        (3, "2020-03-04"), (4, "2020-03-05")]
    assert "Previously Activity" in groups[3]["basis"]


def test_competing_destinations_and_scheduled_event():
    groups, positions = sample()
    places = [("A", 22, 121), ("B", 22.01, 121)]
    trip_pass(groups, positions, distance, places)
    assert all(g["name"] == "Activity" for g in groups)
    groups[3]["basis"] = "Scheduled event"
    trip_pass(groups, positions, distance, places[:1])
    assert groups[3]["name"] == "Activity"
    assert groups[4]["name"] == "A"


def test_no_base_no_trip():
    groups, positions = sample()
    trip_pass(groups[2:8], positions, distance, [("A", 22, 121)])
    assert all(g["name"] == "Activity" for g in groups)


def journey():
    groups, positions = sample()
    positions[5], positions[6] = (23, 121), (24, 121)
    for g, clock in zip(groups[4:7], ("10:00", "12:00", "15:00")):
        g["files"][0]["time"] = clock
    return groups, positions


def test_one_return_stop_preserves_home_activity():
    groups, positions = journey()
    trip_pass(groups, positions, distance, [("Coast", 22, 121)])
    assert [g["name"] for g in groups[4:7]] == ["Coast", "Coast", "Activity"]
    assert "Return stop" in groups[5]["basis"]


def test_return_requires_direct_route_and_confirmed_arrival():
    for changes in ({5: (23, 123)}, {5: None}, {6: None}, {6: (23.5, 121)}):
        groups, positions = journey()
        trip_pass(groups, positions | changes, distance, [("Coast", 22, 121)])
        assert groups[5]["name"] == "Activity"


def test_return_protects_scheduled_and_long_stops():
    for scheduled in (True, False):
        groups, positions = journey()
        if scheduled:
            groups[5]["basis"] = "Scheduled event"
        else:
            groups[5]["files"].append(dict(url=5, time="14:00"))
        trip_pass(groups, positions, distance, [("Coast", 22, 121)])
        assert groups[5]["name"] == "Activity"
