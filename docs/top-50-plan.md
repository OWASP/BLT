# BLT Top 50

A contributor recognition list like GSSOC's top 50 (#project-blt feedback item 36). It runs as its own
event on the hackathon site, next to the GSoC warmup:
<https://hackathons.owaspblt.org/hackathon.html?slug=top-50-2027-s1>.

Decided by Donnie (2026-12-03): three-month seasons starting January–March 2027, the forge Activity
points, the four caps below, and a certificate and profile badge as the prize. On 2027-01-01: run it on
the hackathon site, not a new one.

## Score

Points come from the forge's Activity weights, read from its `pulse` API on every refresh, so a change
there applies to the whole season.

| Kind | Points |
| --- | --- |
| merged pull request | 10 |
| review of someone else's pull | 4 |
| closing an accepted issue | 3 |
| issue accepted by ForkBot's triage | 2, up to 3 a day |
| pull opened, issue opened, comment | 0 |

One difference from the Activity tab: it gives 1 point per commit (5 a day), and the season gives none.
Commits carry git names rather than accounts, and the merged pull already pays for them.

Caps and limits on top:

- **Rate cap.** The first 3 merged pulls a day and 20 a month count (UTC).
- **Size floor.** A pull that changes fewer than 10 lines (added plus removed) outside docs and
  lockfiles scores 1. Whitespace-only changes and renames count as 0 lines, and so does a docs-only
  pull. `fullPointPulls` restores full points for a small but valuable fix.
- **Stay merged.** Merge points are pending for 14 days. A merged `Revert ...` pull that names the
  original (`#123` or its quoted title) inside that time removes them. A revert made without a pull is
  not detected; list the original in `excludePulls`.
- **Comment cap.** Comments earn nothing, so there is nothing to cap.
- **Reviews** need a written body or a line comment. One per reviewer and pull, the first two
  contributors on each pull, and one a week for the same reviewer and author. Maintainers' reviews don't
  use up those two places. Co-authors can't review their own pull.
- **AI policy.** A pull without the AI model field scores 0.

Ties: more merged pulls, then more pending points, then whoever reached the score first.

## The list

- **Humans only;** bots are skipped.
- **Maintainers are listed apart,** so the 50 places go to contributors.
- **One person, one row.** `aliases` joins a second account to the main one.
- **Removals** (`excludePeople`) are shown on the page with a short public reason.

All of these are settings in the event's `season` block in
`blt-hackathons/public/js/hackathons-config.js`. The scoring is `blt-hackathons/season_score.py`.

## Dates

- Season 1 counts activity from 1 January to 31 March 2027 (UTC). Season 2 is April–June, and so on.
- Standings refresh every six hours with the other hackathons.
- The list is final on 15 April 2027, once the last merges have had their 14 days. Before then,
  maintainers look over the top 60.

## Still to do

1. Announce it in #project-blt and on the forge.
2. Certificates, filled in from the final list, and a profile badge on the forge (by 15 April).
3. Add season 2 to the config before 1 April.
