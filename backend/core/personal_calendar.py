"""Local-only personal calendar suggestions. Never infer who attended."""
from datetime import date
from statistics import median
import re

from .event_pass import holidays, minutes


def matches(day, calendar):
    day = date.fromisoformat(day)
    for entry in calendar["annual"]:
        window = {"birthday": 7, "anniversary": 3, "holiday": 0}[entry["kind"]]
        for year in range(day.year - 1, day.year + 2):
            if year < entry.get("since", 1):
                continue
            try:
                occasion = date.fromisoformat(f"{year}-{entry['month_day']}")
            except ValueError:
                continue
            if abs((occasion - day).days) <= window:
                yield entry
                break


def personal_pass(groups, positions, calendar, distance):
    centers = {}
    occasions = {}
    for i, g in enumerate(groups):
        fixes = [positions[f["url"]] for f in g["files"] if positions.get(f["url"])]
        if fixes:
            centers[i] = tuple(map(median, zip(*fixes)))
    for i, g in enumerate(groups):
        if g["day"] == "Undated" or g["basis"].startswith("Scheduled event"):
            continue
        events = list(matches(g["day"], calendar))
        birthdays = sum(e["kind"] == "birthday" for e in events)
        visual = g.get("visual", "").lower()
        other = [e["label"] for e in events if e["kind"] != "birthday"]
        other.extend(e["label"] for e in calendar.get("milestones", []) if e["day"] == g["day"])
        if other:
            g["basis"] += " · Calendar context: " + ", ".join(other)
        if not birthdays:
            continue
        g["basis"] += f" · {birthdays} birthdays within seven days"
        explicit = re.search(r"\bbirthdays?\b|birthday cake|blowing out candles", visual)
        competing = holidays(g["day"])[0] or re.search(r"new year|wedding|festival|graduation|anniversary", visual)
        if not explicit and (competing or birthdays < 2 or not re.search(r"celebrat|party", visual)):
            continue
        title = "Birthday Gathering" if explicit else "Possible Birthday Gathering"
        occasions.setdefault(g["day"], []).append(i)
        g["name"] = title
        g["basis"] += " · Check occasion and attendees"
        if i not in centers:
            continue
        for j in (i-1, i+1):
            if j not in centers:
                continue
            neighbor = groups[j]
            if neighbor["day"] != g["day"] or neighbor["basis"].startswith("Scheduled event"):
                continue
            if competing_activity(neighbor):
                continue
            first, last = groups[min(i,j)], groups[max(i,j)]
            gap = minutes(last["files"][0]["time"]) - minutes(first["files"][-1]["time"])
            km = distance(centers[i], centers[j])
            if gap <= 180 and km <= .75 and re.search(
                    r"loved ones|gathering|friends|meal|dinner|family", neighbor.get("visual", ""), re.I):
                neighbor["name"] = title
                neighbor["basis"] += f" · Possible related gathering ({gap:.0f} min, {km:.2f} km)"

    for anchors in occasions.values():
        if len(anchors) == 1 and anchors[0] in centers:
            extend_occasion(groups, centers, anchors[0], distance)


def competing_activity(group):
    return re.search(r"birthday|wedding|festival|new year|graduation|anniversary|"
                     r"document|receipt|menu|screenshot|work meeting",
                     group.get("visual", ""), re.I)


def extend_occasion(groups, centers, anchor, distance):
    """Review nearby family sequences across the day without drifting by chaining."""
    event = groups[anchor]
    for step in (-1, 1):
        for j in range(anchor + step, len(groups) if step > 0 else -1, step):
            candidate = groups[j]
            if (candidate["day"] != event["day"] or j not in centers
                    or candidate["basis"].startswith("Scheduled event")
                    or competing_activity(candidate)):
                break
            km = distance(centers[anchor], centers[j])
            if km > .75:
                break
            if candidate["name"] == event["name"]:
                continue
            if len(candidate["files"]) < 3 or not re.search(
                    r"\b(family|relatives|loved ones|reunion)\b", candidate.get("visual", ""), re.I):
                break
            previous = candidate["name"]
            candidate["name"] = event["name"]
            candidate["basis"] += (f" · Same-day family activity {km:.2f} km from gathering"
                                   f" · Previously {previous} · Review this merge")
