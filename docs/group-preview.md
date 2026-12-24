# Taiwan first-pass preview

Use `--regions --second-pass --places Taiwan-places.json` for region suggestions.
This enables trips and outings. Include multiple months in one preview to recognize
repeat visits in either direction. Only the local attraction list and photo evidence
are used. Regions approximate areas, not administrative boundaries.

* On a detected trip, consecutive days with the same unambiguous visitor center
  prefix can use that name instead of a forest or park marker. Explicit destination
  lists disable this substitution.
* Scenic areas and lake prefixes need three distinct nearby map labels within
  4 km and a marker within 3 km. A previously grouped adjacent sequence within
  3 km and one hour can follow. Direct riverside park matches also seed repeats.
* A different date within 2 km can reuse the region. Out to 5 km it also needs
  an adjacent unclaimed stop within 2 km of the seed and a gap under or equal
  to three hours. Conflicting regions are skipped. A recurring region can replace
  a park title. Other specific venues retain their names.
* Suggestions preserve prior titles in the evidence. New regional labels use
  local map spelling. Review these before combining.

Use `--outings --places Taiwan-places.json` to compare visits within a single
preview, including across months. No visit history is stored between runs.
An unambiguous GPS attraction with at least three fixes can name adjacent
sequences within 500 m and an hour. Riverside park names ending in 河濱公園
or “ Riverside Park” supply a regional prefix with a 5 km radius and gaps
up to three hours. Other regional naming patterns are not yet supported.

A different day within 300 m of an original sequence can borrow its unique
label. For a single regional source, adjacent sequences must be within 1 km
of that original point with gaps up to five hours. Each candidate must be
within eight hours of its anchor. Borrowed titles cannot seed another date.
Missing positions, scheduled events, recognized holidays, trips and return
stops interrupt expansion. The personal calendar runs afterward. Review
suggestions before combining, particularly where unrelated activities share
a neighborhood or the same short title.

Add `--trips --second-pass --places Taiwan-places.json` to suggest a shared
destination separately on each local day. The trip pass uses national park
and forest labels as regional markers, stripping the park suffix and translating
墾丁 to Kenting. Supply `--destinations regions.json` in the same name/latitude/longitude
format to replace these markers with your own regional centers. With trips enabled,
visual titles also replace time-only placeholders before event matching.

At least five GPS days are needed, with a majority of daily centers within
20 km of the median base. Sequence medians at least 50 km away must match
one unique regional name within 20 km on consecutive dates. Scheduled events
and recognized holidays retain priority. The personal calendar runs last.
On the final day, one intervening stop of at most an hour can inherit the
trip title if GPS confirms arrival within 20 km of home within ten hours
of departure that day. The stop must be outside home and destination areas,
at least 10 km closer to home, and add at most 15% to straight-line distance.
The arrival sequence stays separate. A travel-only sample may lack a reliable base.

Use `--personal-calendar FILE` for a local JSON object with an `annual` array.
Each entry has `kind` (birthday, anniversary or holiday), `month_day` (MM-DD),
`label` and optional `since` year. Optional `milestones` use ISO `day` and `label`.
Keep private inputs outside the repository. The HTML can include milestone and anniversary labels.
Use `--visual-titles FILE` with a JSON object mapping each sequence's first file URI
to a local visual title. Without this evidence birthdays appear as counts only.
The matcher suggests a possible gathering for a party or celebration within a week
of multiple birthdays. A direct birthday cue needs just one nearby birthday.
Adjacent social sequences within three hours and 750 m are considered for review.
With one birthday gathering on a local date, the preview also checks contiguous
family activities earlier and later that day. A longer-gap sequence needs at
least three photos, a family cue in its visual title and a median GPS position
within 750 m of the gathering itself. Missing coordinates, scheduled events
and competing activities stop expansion. The review preserves the prior title.

Add `--second-pass` to show holiday context and propose same-day merges. The calendar includes selected fixed holidays and Chinese New Year, its eve and Lantern Festival for 2000–2035. Adjacent dates are clues only. Automatic holiday naming needs matching visual evidence supplied to `second_pass` by a caller. The folder CLI alone does not run a vision model. Explicit scheduled events retain their names.

Sequences of up to five photos can join an outing with at least six photos and triple their size, within 45 minutes and 5 km or two hours and 500 m. Both need coordinates. Review these proposals before accepting them. Generic matching titles such as portraits get separate names after gaps over four hours. Use Show sequences to review the original boundaries.

From backend, run `python -m core.group_preview "D:\Sample" "D:\Review.html"` with a local folder and a new output filename. Open the resulting private HTML locally. It contains file paths and capture times, loads originals from disk and makes no network requests. Moving the source files breaks the links. Some browsers cannot display HEIC.

Takeout timestamps and offset-aware camera times convert to UTC+8. For plain camera times, GPS time within ten minutes corroborates Taiwan time. An eight-hour difference suggests a UTC camera. Check clock conflicts and filename times manually. Date-only and missing timestamps remain separate.

A new local day, a gap over 30 minutes or a distance over 2 km from the sequence's first GPS position starts another sequence. Review singles and reuse a nearby name when appropriate. Enter an occasion or place in the short name field and select Combine. Matching names ignore case and surrounding spaces within one date. Show sequences to undo a grouping by renaming a constituent sequence.

Optional `--places Taiwan-places.json` accepts a local JSON array of rows like `[["Example Park",24,120]]`. The January trial uses AttractionName, PositionLat and PositionLon from the [Taiwan Tourism Administration](https://data.gov.tw/dataset/7777), Open Government Data License 1.0. The program makes no online queries.

Optional `--events events.json` accepts a local array such as `[{"day":"2016-01-01","start":"11:00:00","end":"14:00:00","name":"Family Lunch"}]`. A single matching name covering the whole sequence takes priority. Otherwise the nearest attraction to the median GPS position must be within 800 m with three fixes, or 150 m for fewer fixes or recognized routes. Competing names within 100 m of the nearest distance prevent a suggestion. Check all suggestions, especially indoor venues. Unresolved groups use the time or a number.

Names are browser-local when supported and keyed to the preview path and first photo. Use a fresh HTML filename for an independent run. Classification and desktop integration are outside this preview.
