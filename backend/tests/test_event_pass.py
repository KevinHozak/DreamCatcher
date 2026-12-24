from core.event_pass import holidays, second_pass
from core.group_preview import distance
from core.personal_calendar import personal_pass


def test_birthday_window_crosses_year_and_needs_visual_evidence():
    calendar = {"annual": [{"kind": "birthday", "month_day": day}
                           for day in ("12-31", "01-05")]}
    items = [group(title, "11:00:00", 3, day) for title, day in [
        ("Menu", "2016-01-02"), ("Celebration", "2016-01-02"),
        ("New Year Celebration", "2016-01-01"), ("Party", "2016-03-01")]]
    personal_pass(items, {}, calendar, distance)
    assert [g["name"] for g in items] == [
        "Menu", "Possible Birthday Gathering", "New Year Celebration", "Party"]


def test_birthday_nearby_groups_need_time_and_place():
    calendar = {"annual": [{"kind": "birthday", "month_day": "06-10"}]}
    items = [group(title, clock, 2, "2017-06-12") for title, clock in [
        ("Family Outing", "09:00:00"), ("Birthday Cake", "17:00:00"), ("Dinner", "18:00:00")]]
    personal_pass(items, {g["name"]: (24, 120) for g in items}, calendar, distance)
    assert [g["name"] for g in items] == ["Family Outing", "Birthday Gathering", "Birthday Gathering"]


def group(title, clock, size, day="2016-02-08"):
    return dict(day=day, name=title, visual=title, basis="Image",
                files=[dict(url=title, time=clock)] * size)


def test_calendar_does_not_claim_unrelated_photos():
    assert holidays("2016-02-07")[0] == "Chinese New Year’s Eve"
    assert holidays("2016-02-21") == (None, ["Lantern Festival"])
    assert holidays("2016-02-22")[0] == "Lantern Festival"
    groups = [group("Red Envelopes", "10:00:00", 8), group("Menu", "11:00:00", 1)]
    second_pass(groups, {}, distance)
    assert [g["name"] for g in groups] == ["Chinese New Year", "Menu"]


def test_daylong_family_activity_before_and_after_without_location_drift():
    calendar = {"annual": [{"kind": "birthday", "month_day": "06-10"}]}
    items = [group(title, clock, 4, "2017-06-10") for title, clock in [
        ("Family Walk", "07:00:00"), ("Family Picnic", "08:00:00"),
        ("Dinner", "12:00:00"), ("Birthday Cake", "13:00:00"),
        ("Family Games", "21:00:00")]]
    positions = {g["name"]: (24, 120) for g in items}
    positions.update({"Family Walk": (24.009, 120), "Family Picnic": (24.005, 120)})
    personal_pass(items, positions, calendar, distance)
    assert [g["name"] for g in items] == ["Family Walk"] + ["Birthday Gathering"] * 4


def test_daylong_excludes_missing_gps_scheduled_and_unrelated_sequences():
    calendar = {"annual": [{"kind": "birthday", "month_day": "06-10"}]}
    for title, basis, gps in [("Family Trip", "Image", None),
                              ("Family Meal", "Scheduled event", (24, 120)),
                              ("Family Wedding", "Image", (24, 120)),
                              ("Shop", "Image", (24, 120))]:
        items = [group(title, "08:00:00", 5, "2017-06-10"),
                 group("Birthday Cake", "16:00:00", 6, "2017-06-10")]
        items[0]["basis"] = basis
        personal_pass(items, {title: gps, "Birthday Cake": (24, 120)}, calendar, distance)
        assert items[0]["name"] == title


def test_direct_merge_and_long_gap():
    groups = [group("Portraits", "09:00:00", 8), group("Trail", "09:40:00", 2),
              group("Portraits", "19:00:00", 2)]
    second_pass(groups, {"Portraits": (24, 120), "Trail": (24.03, 120)}, distance)
    assert [g["name"] for g in groups] == ["Portraits", "Portraits", "Portraits 1900"]


def test_no_cross_date_or_distant_merge():
    groups = [group("Park", "22:00:00", 12), group("Dinner", "22:30:00", 2),
              group("City", "00:01:00", 1, "2016-02-09")]
    second_pass(groups, {"Park": (24, 120), "Dinner": (25, 120), "City": (24, 120)}, distance)
    assert [g["name"] for g in groups] == ["Park", "Dinner", "City"]
