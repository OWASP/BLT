#!/usr/bin/env python3
"""Certificates for everyone on a season's final list (the BLT Top 50).

    python3 scripts/generate_certificates.py top-50-2027-s1            # the final list, from the live site
    python3 scripts/generate_certificates.py top-50-2027-s1 --sample   # one sample, any time

Writes public/certificates/<slug>/<username>.jpg. Refuses to run before the season's finalAt,
or while merge points are pending. Then set
`certificates: true` in the event's `season` block so the leaderboard links to them.

--names names.json   {"username": "Name to print"}; the forge username is printed otherwise
--data file.json     read the standings from a file instead of the live site

Needs Pillow and the DejaVu fonts (Debian: fonts-dejavu).
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BACKGROUND = ROOT.parent / "blt-gsoc/certificates/2026-interns/assets/certificate-background.png"
LOGO = ROOT.parent / "blt-gsoc/images/logo.png"
SITE = "https://hackathons.owaspblt.org"
DEJAVU = "/usr/share/fonts/truetype/dejavu/"
SIGNATURE = ROOT / "scripts/assets/signature.png"
SERIF, BOLD = DEJAVU + "DejaVuSerif.ttf", DEJAVU + "DejaVuSerif-Bold.ttf"
SANS = DEJAVU + "DejaVuSans-Bold.ttf"
NAVY, RED, GOLD, INK, BROWN = "#0b1830", "#c8102e", "#8f6f2f", "#26354d", "#6b5b3e"
WIDTH, HEIGHT = 1920, 1080


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def long_date(when):
    return f"{when:%B} {when.day}, {when.year}"


def work_summary(row):
    """"8 merged pull requests, 4 reviews and 9 accepted issues"."""
    counts = [(row.get("merged", 0) + row.get("smallMerged", 0), "merged pull request"), (row.get("reviews", 0), "review"),
              (row.get("issuesAccepted", 0), "accepted issue"), (row.get("issuesClosed", 0), "closed issue")]
    parts = [f"{n:,} {label}{'' if n == 1 else 's'}" for n, label in counts if n]
    return " and ".join([", ".join(parts[:-1]), parts[-1]] if len(parts) > 1 else parts)


def recipients(data, now):
    """Everyone with a place on the final list, best first. Raises ValueError before it is final."""
    season = data["stats"]["season"]
    final_at = parse_time(season["finalAt"])
    if now < final_at:
        raise ValueError(f"the list is not final until {season['finalAt']}")
    if any(row.get("pendingMerged") for row in season["standings"]):
        raise ValueError("some merge points are still pending; refresh the event's data first")
    return [row for row in season["standings"] if row["rank"] <= season["size"] and row["points"] > 0]


def file_name(username):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", username):
        raise ValueError(f"unexpected username {username!r}")
    return f"{username.lower()}.jpg"


def centered(draw, x, y, text, font, size, fill, max_width=None):
    face = ImageFont.truetype(font, size)
    while max_width and draw.textlength(text, font=face) > max_width and size > 20:
        size -= 2
        face = ImageFont.truetype(font, size)
    draw.text((x, y), text, font=face, fill=fill, anchor="mm")


def render(row, name, data):
    image = Image.open(BACKGROUND).convert("RGB").resize((WIDTH, HEIGHT), Image.LANCZOS)
    draw = ImageDraw.Draw(image)
    middle = WIDTH // 2
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.resize((round(70 * logo.width / logo.height), 70), Image.LANCZOS)
    brand = ImageFont.truetype(SANS, 46)
    left = middle - (logo.width + 16 + draw.textlength("OWASP BLT", font=brand)) / 2
    image.paste(logo, (round(left), 182), logo)
    draw.text((left + logo.width + 16, 219), "OWASP BLT", font=brand, fill=NAVY, anchor="lm")

    start, end = parse_time(data["startTime"]), parse_time(data["endTime"])
    centered(draw, middle, 306, "CERTIFICATE OF ACHIEVEMENT", BOLD, 54, NAVY)
    centered(draw, middle, 372, "THIS CERTIFICATE IS PROUDLY PRESENTED TO", SERIF, 24, GOLD)
    centered(draw, middle, 448, name, BOLD, 74, RED, 1250)
    centered(draw, middle, 528, f"for finishing number {row['rank']} on the", SERIF, 28, INK)
    centered(draw, middle, 582, data["name"].replace("BLT", "OWASP BLT", 1).upper(), BOLD, 40, NAVY, 1300)
    centered(draw, middle, 636, f"the contributors who did the most from {start:%B} to {end:%B %Y}", SERIF, 26, INK)
    centered(draw, middle, 690, f"{row['points']:,} points: {work_summary(row)}", BOLD, 24, RED, 1200)
    centered(draw, middle, 744, f"Awarded {long_date(parse_time(data['stats']['season']['finalAt']))}", SERIF, 23, BROWN)

    centered(draw, 324, 804, "TOP", SANS, 32, "#f3d9a0")
    centered(draw, 324, 848, str(data["stats"]["season"]["size"]), SANS, 62, "#f3d9a0")
    signature = Image.open(SIGNATURE)
    image.paste(signature, (1456 - signature.width // 2, 790 - signature.height // 2), signature)
    centered(draw, 1456, 838, "Donnie Brown, OWASP BLT Project Lead", SERIF, 20, BROWN)
    return image


def load(slug, path):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    request = Request(f"{SITE}/hackathon-data/{slug}.json", headers={"User-Agent": "BLT-Hackathons-Certificates/1.0"})
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--names")
    parser.add_argument("--data")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9-]+", args.slug):
        parser.error("slug may hold only a-z, 0-9 and -")
    data = load(args.slug, args.data)
    out = Path(args.out) if args.out else ROOT / "public/certificates" / args.slug
    names = json.loads(Path(args.names).read_text(encoding="utf-8")) if args.names else {}
    if args.sample:
        rows = [{"username": "sample-contributor", "rank": 1, "points": 143, "merged": 8, "reviews": 12, "issuesAccepted": 7}]
        names = {"sample-contributor": "Sample Contributor"}
    else:
        try:
            rows = recipients(data, datetime.now(timezone.utc))
        except ValueError as exc:
            sys.exit(f"{args.slug}: {exc}")
    out.mkdir(parents=True, exist_ok=True)
    for row in rows:
        target = out / file_name(row["username"])
        render(row, names.get(row["username"], row["username"]), data).save(target, quality=82, optimize=True)
        print(target)


if __name__ == "__main__":
    main()
