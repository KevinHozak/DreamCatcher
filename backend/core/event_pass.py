"""Local event suggestions. Input is chronological, with no path-based naming."""
from datetime import date, timedelta, time
from statistics import median
import re

# .NET ChineseLunisolarCalendar.ToDateTime(year, 1, 1, 0, 0, 0, 0)
NEW_YEAR = """2000-02-05 2001-01-24 2002-02-12 2003-02-01 2004-01-22
2005-02-09 2006-01-29 2007-02-18 2008-02-07 2009-01-26
2010-02-14 2011-02-03 2012-01-23 2013-02-10 2014-01-31
2015-02-19 2016-02-08 2017-01-28 2018-02-16 2019-02-05
2020-01-25 2021-02-12 2022-02-01 2023-01-22 2024-02-10
2025-01-29 2026-02-17 2027-02-06 2028-01-26 2029-02-13
2030-02-03 2031-01-23 2032-02-11 2033-01-31 2034-02-19
2035-02-08""".split()


def holidays(day):
    d = date.fromisoformat(day)
    calendar = {date(d.year, 1, 1): "New Year's Day", date(d.year, 12, 25): "Christmas",
                date(d.year, 12, 31): "New Year's Eve", date(d.year, 10, 10): "National Day"}
    if 2000 <= d.year <= 2035:
        lunar = date.fromisoformat(NEW_YEAR[d.year - 2000])
        calendar[lunar - timedelta(days=1)] = "Chinese New Year’s Eve"
        calendar[lunar] = "Chinese New Year"
        calendar[lunar + timedelta(days=14)] = "Lantern Festival"
    return calendar.get(d), [name for when, name in calendar.items() if abs((when-d).days) == 1]


def minutes(clock):
    t = time.fromisoformat(clock)
    return t.hour * 60 + t.minute + t.second / 60


def second_pass(groups, positions, distance):
    """Keep sequence membership intact. Change only editable proposals."""
    centers = []
    originals = [g["name"] for g in groups]
    for g in groups:
        fixes = [positions[f["url"]] for f in g["files"] if positions.get(f["url"])]
        centers.append(tuple(map(median, zip(*fixes))) if fixes else None)
        if g["day"] == "Undated" or g["basis"] == "Scheduled event":
            continue
        event, nearby = holidays(g["day"])
        if event:
            g["basis"] += " · Calendar: " + event
            evidence = g.get("visual", "").lower()
            if (event.startswith("Chinese New Year") and re.search(r"red envelopes|new year|lion dance", evidence)
                    or event == "Lantern Festival" and "lantern" in evidence
                    or event.lower() in evidence):
                g["name"] = event
        elif nearby:
            g["basis"] += " · Adjacent day only: " + ", ".join(nearby)

    # Start with large anchor sequences. Only join a smaller sequence to a
    # direct anchor, never through a chain of already absorbed photos.
    sizes = [len(g["files"]) for g in groups]
    anchors = []
    for i in sorted(range(len(groups)), key=lambda k: -sizes[k]):
        g = groups[i]
        if g["day"] == "Undated" or not centers[i] or g["basis"].startswith("Scheduled event"):
            continue
        candidates = []
        for j in anchors:
            other = groups[j]
            if other["day"] != g["day"] or other["name"] == g["name"]:
                continue
            left, right = (g, other) if i < j else (other, g)
            gap = minutes(right["files"][0]["time"]) - minutes(left["files"][-1]["time"])
            km = distance(centers[i], centers[j])
            small = sizes[i] <= 5 and sizes[j] >= 3 * sizes[i]
            if small and ((gap <= 45 and km <= 5) or (gap <= 120 and km <= .5)):
                if any(groups[k]["name"] != other["name"] for k in range(min(i,j)+1, max(i,j))):
                    continue
                candidates.append((gap, km, j))
        if candidates:
            gap, km, j = min(candidates)
            g["name"] = groups[j]["name"]
            g["basis"] += f" · Nearby sequence {gap:.0f} min, {km:.1f} km · check merge"
        elif sizes[i] >= 6:
            anchors.append(i)

    last = {}
    for i, g in enumerate(groups):
        if g["day"] == "Undated":
            continue
        key = (g["day"], g["name"].casefold())
        if key in last:
            j = last[key]
            gap = minutes(g["files"][0]["time"]) - minutes(groups[j]["files"][-1]["time"])
            if gap > 240 and re.search(r"portrait|selfie|photos|meal|dinner|walk", key[1]):
                g["name"] += " " + g["files"][0]["time"][:5].replace(":", "")
                g["basis"] += " · Separate after long gap"
        last[key] = i
        if originals[i] != g["name"]:
            g["basis"] += " · Previously " + originals[i]
