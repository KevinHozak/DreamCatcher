"""Suggest outings from independent GPS matches in the current preview."""
import re
from statistics import median

from .event_pass import holidays, minutes


def outing_pass(groups, positions, distance):
    centers = {}
    seeds = {}
    for i, g in enumerate(groups):
        if (g["day"] == "Undated" or g["basis"].startswith("Scheduled event")
                or "Multi-day trip" in g["basis"] or "Return stop" in g["basis"]
                or g["name"] == holidays(g["day"])[0]):
            continue
        fixes = [positions[f["url"]] for f in g["files"] if positions.get(f["url"])]
        if not fixes:
            continue
        centers[i] = tuple(map(median, zip(*fixes)))
        if g.get("venue") == g["name"] and len(fixes) >= 3:
            seeds[i] = re.sub(r"(河濱公園| Riverside Park)$", "", g["venue"]) or g["venue"]

    # A repeated visit can borrow a label but cannot teach it to another day.
    anchors = seeds.copy()
    repeat_regions = {}
    for i, pt in centers.items():
        if groups[i].get("venue"):
            continue
        matches = [j for j in seeds if groups[j]["day"] != groups[i]["day"]
                   and distance(pt, centers[j]) <= .3]
        if len({seeds[j] for j in matches}) == 1:
            origin = matches[0]
            anchors[i] = seeds[origin]
            if len(matches) == 1 and seeds[origin] != groups[origin]["venue"]:
                repeat_regions[i] = centers[origin]

    proposals = {}
    for i, label in anchors.items():
        anchor = groups[i]
        # A landmark is only strong evidence for its immediate surroundings.
        regional = i in seeds and label != anchor["venue"]
        radius = 5 if regional else .5
        proposals.setdefault(i, set()).add(label)
        for step in (-1, 1):
            j = i + step
            while j in centers and groups[j]["day"] == anchor["day"]:
                if j in anchors or groups[j].get("venue"):
                    break
                if i in repeat_regions:
                    if distance(repeat_regions[i], centers[j]) > 1:
                        break
                elif distance(centers[i], centers[j]) > radius:
                    break
                left, right = sorted((j, j-step))
                gap = minutes(groups[right]["files"][0]["time"]) - minutes(groups[left]["files"][-1]["time"])
                first, last = sorted((i, j))
                span = minutes(groups[last]["files"][-1]["time"]) - minutes(groups[first]["files"][0]["time"])
                limit = 300 if i in repeat_regions else (180 if regional else 60)
                if gap > limit or span > 480:
                    break
                proposals.setdefault(j, set()).add(label)
                j += step

    for i, labels in proposals.items():
        if len(labels) != 1:
            continue
        g = groups[i]
        label = labels.pop()
        if g["name"] != label:
            reason = "Repeat GPS visit" if i in anchors and i not in seeds else "Local outing"
            g["basis"] += f" · {reason} · Previously " + g["name"]
            g["name"] = label
