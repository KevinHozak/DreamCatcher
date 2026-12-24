from datetime import datetime, timedelta
import json
import pytest
from PIL import Image
from core.group_preview import capture, preview, sequences, suggest


def test_event_precedence_and_place_ambiguity():
    group = dict(day="2016-01-01", files=[dict(time="12:00:00")])
    fixes = [(24, 120)] * 4
    places = [("國立博物院", 24, 120), ("博物-院", 24.0001, 120)]
    assert suggest(group, fixes, places, [])[0] == "國立博物院"
    places.append(("Park", 24, 120))
    assert suggest(group, fixes, places, [])[0].startswith("Photos ")
    event = dict(day=group["day"], start="11:00:00", end="13:00:00", name="Birthday")
    assert suggest(group, fixes, places, [event])[0] == "Birthday"
    assert suggest(group, fixes, [("自行車道", 24.005, 120)], [])[0].startswith("Photos ")


def test_gap_midnight_and_gps_anchor(tmp_path):
    start = datetime(2026, 1, 1, 22)
    rows = [(start + timedelta(minutes=m), tmp_path / str(m), gps, "Camera")
            for m, gps in [(0, (24, 120)), (30, None), (31, (24.01, 120)),
                           (32, (24.02, 120)), (63, None), (119, None), (120, None)]]
    assert [len(g["files"]) for g in sequences(reversed(rows))] == [3, 1, 1, 1, 1]


def test_taiwan_midnight_and_uncertain_files(tmp_path):
    sidecar = tmp_path / "input.json"
    sidecar.write_text(json.dumps({"photoTakenTime": {"timestamp": "57600"}}))
    assert capture(tmp_path / "test.jpg", sidecar)[0] == datetime(1970, 1, 2)
    paths = [tmp_path / name for name in ("2016-01-01 03.49.23.jpg", "20160101.jpg", "unknown.jpg")]
    for path in paths:
        Image.new("RGB", (8, 8)).save(path)
    original = [path.read_bytes() for path in paths]
    dest = tmp_path / "review.html"
    groups = preview(paths, dest)
    assert [g["day"] for g in groups] == ["2016-01-01", "Undated", "Undated"]
    assert groups[0]["files"][0]["time"] == "03:49:23"
    with pytest.raises(FileExistsError):
        preview(paths, dest)
    assert original == [path.read_bytes() for path in paths]
