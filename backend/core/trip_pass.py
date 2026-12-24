"""Suggest regional titles from repeated days away from a frequent location."""
from collections import defaultdict
from datetime import date, timedelta
from statistics import median
import re

from .event_pass import holidays, minutes
from .geography import trip_regions


def _return_stop(tail, centers, home, distance, destinations):
    """Require an uninterrupted GPS trail ending back in the home area."""
    if len(tail) != 3 or tail[0]["day"] != tail[-1]["day"]:
        return False
    departure, stop, arrival = tail
    if any(id(g) not in centers for g in tail):
        return False
    start, via, end = (centers[id(g)] for g in tail)
    if distance(end, home) > 20 or distance(via, home) <= 20:
        return False
    if stop["basis"].startswith("Scheduled event") or stop["name"] == holidays(stop["day"])[0]:
        return False
    if any(distance(via, (lat, lon)) <= 20 for _, lat, lon in destinations):
        return False
    elapsed = minutes(arrival["files"][0]["time"]) - minutes(departure["files"][-1]["time"])
    duration = minutes(stop["files"][-1]["time"]) - minutes(stop["files"][0]["time"])
    direct = distance(start, home)
    remaining = distance(via, home)
    return (0 < elapsed <= 600 and 0 <= duration <= 60
            and remaining <= direct - 10
            and distance(start, via) + remaining <= direct * 1.15)


def regional_places(places):
    for label, lat, lon in places:
        region = re.sub(r"(國家森林遊樂區|國家公園| National Park| National Forest)$", "", label)
        if region and region != label:
            yield region, lat, lon


def trip_pass(groups, positions, distance, destinations, *, regions=False):
    days = defaultdict(list)
    centers = {}
    order = {id(g): i for i, g in enumerate(groups)}
    for g in groups:
        if g["day"] == "Undated":
            continue
        fixes = [positions[f["url"]] for f in g["files"] if positions.get(f["url"])]
        if fixes:
            centers[id(g)] = tuple(map(median, zip(*fixes)))
            days[date.fromisoformat(g["day"])].append((g, centers[id(g)]))

    # One vote per day so a photo-heavy holiday cannot dominate by volume.
    votes = [tuple(map(median, zip(*(pt for _, pt in rows)))) for rows in days.values()]
    if len(votes) < 5:
        return
    home = tuple(map(median, zip(*votes)))
    if sum(distance(home, pt) <= 20 for pt in votes) <= len(votes) / 2:
        return

    destinations = tuple(destinations)
    hits = defaultdict(lambda: defaultdict(list))
    for day, rows in days.items():
        for g, pt in rows:
            if distance(home, pt) < 50:
                continue
            match = {label for label, lat, lon in destinations
                     if abs(lat - pt[0]) < .2 and distance((lat, lon), pt) <= 20}
            if len(match) == 1:
                hits[match.pop()][day].append(g)
    for label, dates in hits.items():
        regional = trip_regions(dates) if regions else {}
        for day, rows in dates.items():
            if not any(day + timedelta(days=n) in dates for n in (-1, 1)):
                continue
            title = regional.get(day, {"墾丁": "Kenting"}.get(label, label))
            for g in rows:
                if g["basis"].startswith("Scheduled event") or g["name"] == holidays(g["day"])[0]:
                    continue
                g["basis"] += f" · Multi-day trip near {label} · Previously " + g["name"]
                g["name"] = title
            if day + timedelta(days=1) not in dates:
                i = order[id(rows[-1])]
                if _return_stop(groups[i:i+3], centers, home, distance, destinations):
                    stop = groups[i+1]
                    stop["basis"] += f" · Return stop from {title} · Previously " + stop["name"]
                    stop["name"] = title
