"""Offline regional evidence from map labels, independent of archive paths."""
from collections import defaultdict
from datetime import timedelta
import re
from statistics import median

from .event_pass import holidays, minutes


def trip_regions(dates):
    """Require the same visitor center area on consecutive trip days."""
    votes = defaultdict(set)
    for day, rows in dates.items():
        for g in rows:
            match = re.fullmatch(r"(.{2,20})(?:遊客中心| Visitor Cent(?:er|re))", g.get("venue") or "")
            if match:
                votes[day].add(match[1])
    result = {}
    for day, labels in votes.items():
        if len(labels) == 1 and any(votes.get(day + timedelta(days=n)) == labels for n in (-1, 1)):
            result[day] = next(iter(labels))
    return result


def _regions(places):
    for name, lat, lon in places:
        area = re.fullmatch(r"(.{2,20}?)(?:國家風景區|風景區| Scenic Area)", name)
        lake = re.match(r"^([一-鿿]{1,4}?[潭湖])", name)
        if area or lake:
            yield (area or lake)[1], (lat, lon)


def region_pass(groups, positions, places, distance):
    markers = list(_regions(places))
    centers = {}
    seeds = []
    for i, g in enumerate(groups):
        if (g["day"] == "Undated" or g["basis"].startswith("Scheduled event")
                or "Multi-day trip" in g["basis"] or "Return stop" in g["basis"]
                or g["name"] == holidays(g["day"])[0]):
            continue
        fixes = [positions[f["url"]] for f in g["files"] if positions.get(f["url"])]
        if not fixes:
            continue
        pt = centers[i] = tuple(map(median, zip(*fixes)))
        if len(fixes) < 3:
            continue
        venue = g.get("venue") or ""
        river = re.fullmatch(r"(.{2,20})(?:河濱公園| Riverside Park)", venue)
        if river and g["name"] == river[1]:
            seeds.append((river[1], i))
        nearby = {label for label, mark in markers if abs(mark[0]-pt[0]) < .04
                  and distance(pt, mark) <= 3}
        supported = {label for label in nearby if len({
            name for name, lat, lon in places if name.startswith(label)
            and distance(pt, (lat, lon)) <= 4}) >= 3}
        if len(supported) == 1 and not venue:
            seeds.append((supported.pop(), i))

    # Never enlarge a region from borrowed labels. Keep other venues intact.
    originals = [g["name"] for g in groups]
    for i, pt in centers.items():
        g = groups[i]
        matches = set()
        for label, j in seeds:
            day = groups[j]["day"]
            km = distance(centers[j], pt)
            if i == j or (day == g["day"] and abs(i-j) == 1 and km <= 3
                          and originals[j] == originals[i]
                          and minutes(groups[max(i, j)]["files"][0]["time"])
                          - minutes(groups[min(i, j)]["files"][-1]["time"]) <= 60):
                matches.add((label, day))
            elif day != g["day"] and km <= 5:
                # The outer ring needs an adjacent stop close to the original seed.
                if km <= 2 or any(
                    k in centers and groups[k]["day"] == g["day"]
                    and not groups[k].get("venue")
                    and distance(centers[k], centers[j]) <= 2
                    and minutes(groups[max(i, k)]["files"][0]["time"])
                    - minutes(groups[min(i, k)]["files"][-1]["time"]) <= 180
                    for k in (i-1, i+1)
                ):
                    matches.add((label, day))
        labels = {label for label, _ in matches}
        if len(labels) != 1:
            continue
        label = labels.pop()
        if g["name"] == label:
            continue
        repeat = any(day != g["day"] for _, day in matches)
        if g.get("venue") and not (repeat and re.search(r"公園$| Park$", g["venue"])):
            continue
        reason = "Recurring region" if repeat else "Scenic region"
        g["basis"] += f" · {reason} · Previously " + g["name"]
        g["name"] = label
