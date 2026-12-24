"""Read-only photo grouping. Run from backend with python -m core.group_preview."""
import argparse
import json
import math
import re
from statistics import median
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

from .scanner import PHOTO_EXTS, extract_gps_coordinates, find_json_sidecar

TAIWAN = timezone(timedelta(hours=8))


def capture(path, sidecar):
    if sidecar:
        try:
            stamp = json.loads(sidecar.read_text(encoding="utf-8"))["photoTakenTime"]["timestamp"]
            return datetime.fromtimestamp(int(stamp), TAIWAN).replace(tzinfo=None), "Takeout"
        except (KeyError, TypeError, ValueError, OSError, OverflowError):
            pass
    try:
        with Image.open(path) as image:
            exif = image.getexif()
            tags = exif.get_ifd(34665)
            raw = tags.get(36867) or exif.get(36867)
            local = datetime.strptime(raw, "%Y:%m:%d %H:%M:%S")
            offset = tags.get(36881)
            if offset:
                aware = datetime.strptime(raw + offset, "%Y:%m:%d %H:%M:%S%z")
                return aware.astimezone(TAIWAN).replace(tzinfo=None), "Camera offset"
            gps = exif.get_ifd(34853)
            if gps.get(29) and gps.get(7):
                try:
                    h, m, s = map(float, gps[7])
                    fix = datetime.strptime(gps[29], "%Y:%m:%d") + timedelta(hours=h+8, minutes=m, seconds=s)
                    if abs((fix-local).total_seconds()) < 600:
                        return fix, "GPS"
                    if abs((fix-local).total_seconds()-28800) < 600:
                        return local + timedelta(hours=8), "UTC camera · check"
                    return local, "Clock conflict · check"
                except (ValueError, TypeError, OverflowError, ZeroDivisionError):
                    pass
            return local, "Camera"
    except (ValueError, TypeError, OSError, SyntaxError):
        pass
    match = re.search(r"(20\d\d)[-_]?(\d\d)[-_]?(\d\d)[ T_-]?(\d\d)[.:-]?(\d\d)[.:-]?(\d\d)(?!\d)", path.stem)
    if match:
        try:
            return datetime(*map(int, match.groups())), "Filename · check"
        except ValueError:
            pass
    return None, "Unknown"


def distance(a, b):
    lat, lon, y, x = map(math.radians, (*a, *b))
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 12742 * math.asin(min(1, math.sqrt(h)))


def sequences(rows):
    groups = []
    previous = anchor = None
    for stamp, path, gps, source in sorted(rows, key=lambda r: (r[0] or datetime.max, str(r[1]))):
        reason = None
        if not stamp:
            reason = "Check capture time"
        elif not previous or previous.date() != stamp.date():
            reason = "New day"
        elif stamp - previous > timedelta(minutes=30):
            reason = "Over 30 minutes"
        elif anchor and gps and distance(anchor, gps) > 2:
            reason = "Over 2 km"
        if reason:
            groups.append(dict(day=str(stamp.date()) if stamp else "Undated",
                               reason=reason, files=[], name=f"Group {len(groups)+1:02}"))
            anchor = None
        anchor = anchor or gps
        groups[-1]["files"].append(dict(url=path.as_uri(), time=stamp.strftime("%H:%M:%S") if stamp else "?",
                                         source=source, gps=bool(gps)))
        previous = stamp
    return groups


def suggest(group, fixes, places, events):
    # Only local times and coordinates are evidence. Never use path text.
    times = [f["time"] for f in group["files"]]
    matches = {e["name"] for e in events if group["day"] == e["day"]
               and e["start"] <= times[0] and times[-1] <= e["end"]}
    if len(matches) == 1:
        return matches.pop(), "Scheduled event"
    if fixes:
        center = tuple(map(median, zip(*fixes)))
        nearby = sorted((distance(center, (lat, lon)), name)
                        for name, lat, lon in places
                        if abs(lat-center[0]) < .02 and abs(lon-center[1]) < .02)
        if nearby:
            km, name = nearby[0]
            def normalized(label):
                return re.sub(r"^國立|[\s-]", "", label)

            aliases = [label for dist, label in nearby
                       if dist <= km + .1 and normalized(label) == normalized(name)]
            name = max(aliases, key=len)
            clear = all(normalized(label) == normalized(name)
                        for dist, label in nearby if dist <= km + .1)
            # A route's map marker alone is weak evidence for a visit.
            route = re.search(r"自行車道|步道|單車道|公路", name)
            radius = .8 if len(fixes) >= 3 and not route else .15
            if km <= radius and clear:
                return name, f"GPS median within {round(km*1000)} m of attraction"
    if times[0] == "?":
        return group["name"], "Missing time"
    return "Photos " + times[0].replace(":", ""), "Time only · check name"


def preview(paths, output, places=(), events=(), *, refine=False, personal=None, visual=None,
            trips=False, destinations=None, outings=False, regions=False):
    outings = outings or regions
    trips = trips or regions
    if output.suffix.lower() != ".html":
        raise ValueError("Choose a new HTML output path")
    rows = []
    for path in sorted(set(p.resolve() for p in paths)):
        if path.suffix.lower() not in PHOTO_EXTS or not path.is_file():
            continue
        sidecar = find_json_sidecar(path)
        stamp, source = capture(path, sidecar)
        gps = extract_gps_coordinates(path, sidecar)
        if gps and not (all(isinstance(v, (int, float)) for v in gps)
                        and abs(gps[0]) <= 90 and abs(gps[1]) <= 180 and any(gps)):
            gps = None
        rows.append((stamp, path, gps, source))
    groups = sequences(rows)
    if not groups:
        raise ValueError("No supported photos found")
    positions = {path.as_uri(): gps for _, path, gps, _ in rows}
    for group in groups:
        if visual:
            group["visual"] = visual.get(group["files"][0]["url"], "")
        fixes = [positions[f["url"]] for f in group["files"] if positions[f["url"]]]
        group["name"], group["basis"] = suggest(group, fixes, places, events)
        if outings and group["basis"].startswith("GPS median"):
            group["venue"] = group["name"]
        if (trips or outings) and group.get("visual") and group["basis"].startswith("Time only"):
            group["name"] = group["visual"]
            group["basis"] = "Local visual title"
    if refine:
        from .event_pass import second_pass
        second_pass(groups, positions, distance)
    if trips:
        from .trip_pass import regional_places, trip_pass
        trip_pass(groups, positions, distance,
                  regional_places(places) if destinations is None else destinations,
                  regions=regions and destinations is None)
    if outings:
        from .outing_pass import outing_pass
        outing_pass(groups, positions, distance)
    if regions:
        from .geography import region_pass
        region_pass(groups, positions, places, distance)
    if personal:
        from .personal_calendar import personal_pass
        personal_pass(groups, positions, personal, distance)
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    with output.open("x", encoding="utf-8") as page:
        page.write(template.replace("/*ROWS*/", json.dumps(groups).replace("<", "\\u003c")))
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Taiwan local time photo grouping preview")
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--places", type=Path)
    parser.add_argument("--events", type=Path)
    parser.add_argument("--second-pass", action="store_true")
    parser.add_argument("--trips", action="store_true")
    parser.add_argument("--outings", action="store_true")
    parser.add_argument("--regions", action="store_true")
    parser.add_argument("--destinations", type=Path)
    parser.add_argument("--personal-calendar", type=Path)
    parser.add_argument("--visual-titles", type=Path)
    args = parser.parse_args()
    places = json.loads(args.places.read_text(encoding="utf-8")) if args.places else []
    events = json.loads(args.events.read_text(encoding="utf-8")) if args.events else []
    personal = json.loads(args.personal_calendar.read_text(encoding="utf-8")) if args.personal_calendar else None
    visual = json.loads(args.visual_titles.read_text(encoding="utf-8")) if args.visual_titles else None
    print(len(preview(args.folder.rglob("*"), args.output, places, events, refine=args.second_pass,
                      personal=personal, visual=visual, trips=args.trips, outings=args.outings,
                      regions=args.regions,
                      destinations=json.loads(args.destinations.read_text(encoding="utf-8"))
                      if args.destinations else None)), "sequences")
