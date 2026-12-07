"""Build a static catalogue from Dressmaker exports and the selected save slot."""

import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image


PARTS = ("Bodice", "Skirt", "Sleeve", "Collar")
# These are alternate photos of the same purple dress, visually checked
# against the slot 1 thumbnail and the final export at 16:11:44.
ALTERNATES = {
    "Dressmaker_Dress_20261129_" + stamp: "8dcf6e8e8755496eb5eb849798d2b0e4"
    for stamp in ("160927", "160937", "160946", "160954", "161002")
}
TITLES = {
    "122210": "Blue Hour", "120337": "Rose Quartz",
    "153018": "Midnight Silk", "154615": "Black Velvet",
    "161144": "Ultraviolet", "172247": "Dark Cherry", "184222": "Gilded Noir",
    "194812": "After Dark", "195906": "Magenta Muse", "172533": "Iris in the Ivy",
    "173956": "Lilac Sorbet", "180544": "Pistachio Cream", "182155": "Rose Petal",
    "184309": "Mulberry", "190518": "Teal & Gold", "184455": "Candy Ribbon",
    "190002": "Wildflower", "191912": "Silver Shadow", "193507": "Orchid Bloom",
    "195410": "Stained Glass", "200041": "Midnight Meadow", "202313": "Flower Market",
    "185544": "Marigold", "192107": "Porcelain", "194234": "Fern & Gold",
    "195538": "Copper Current", "201426": "Moonlit Satin", "175328": "Raspberry Frill",
    "184129": "Pearl & Ink", "185659": "Petit Four", "191712": "Pink Chiffon",
    "193251": "Powder Blue", "194215": "Tea Rose", "200453": "Blush Blossom",
    "174221": "Violet Garden", "175654": "Dusty Rose", "181606": "Pink Reverie",
    "m": "Strawberry Fields",
}
FEATURED = ("Violet Garden", "Pink Reverie", "Powder Blue")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def label(value):
    return (value or "").partition(",")[2]


def spaced(value):
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=\d)(?=[A-Za-z])", " ", value)


def pixels(path):
    with Image.open(path) as image:
        rgb = image.convert("RGB").resize((96, 96), Image.Resampling.LANCZOS)
        return np.asarray(rgb, dtype=np.float32)


def photo_date(path):
    match = re.fullmatch(r"Dressmaker_Dress_(\d{8}_\d{6})", path.stem)
    if match:
        return datetime.strptime(match[1], "%Y%m%d_%H%M%S")
    return datetime.fromtimestamp(path.stat().st_mtime)


def images_for(path, name, out):
    full = out / ("look-" + name + ".webp")
    thumb = out / ("look-" + name + "-thumb.webp")
    # Reuse assets by photo identity so adding a new angle cannot shift old files.
    if not all(file.exists() and file.stat().st_mtime >= path.stat().st_mtime
               for file in (full, thumb)):
        with Image.open(path) as original:
            image = original.convert("RGB")
            image.save(full, quality=92, method=5)
            image.thumbnail((560, 560), Image.Resampling.LANCZOS)
            image.save(thumb, quality=86, method=5)
    return {"full": full.relative_to(out).as_posix(), "thumb": thumb.relative_to(out).as_posix()}


def describe(record, commission, title):
    dress = record["dress"]
    quest = label(record.get("questDefinition"))
    recipient = label(commission.get("dressRecipient"))
    if quest in ("RepeatingQuest", "MailOrderQuest"):
        occasion = {"RepeatingQuest": "", "MailOrderQuest": "Mail order"}[quest]
    else:
        words = spaced(quest).split()
        if not recipient and words:
            recipient = words.pop(0)
        if words and words[-1] == "Quest":
            words.pop()
        occasion = " ".join(words)
    if occasion == "Gift":
        occasion = "Gift commission"
    fabrics = list(dict.fromkeys(
        spaced(label(panel.get("fabric"))) for panel in dress["panelStates"]
        if panel.get("placedOnMannequin") and label(panel.get("fabric"))
    ))
    accessories = list(dict.fromkeys(
        spaced(label(item.get("definition"))) for item in dress["accessoryStates"]
        if item.get("placed") and label(item.get("definition"))
    ))
    patterns = {
        part: label(dress.get(part.lower() + "Definition")) for part in PARTS
        if label(dress.get(part.lower() + "Definition"))
        and not label(dress.get(part.lower() + "Definition")).startswith("No ")
    }
    return {
        "title": title or commission.get("customName") or patterns.get("Skirt") or "Dress",
        "recipient": recipient,
        "occasion": occasion,
        "patterns": patterns,
        "fabrics": fabrics,
        "accessories": accessories,
    }


def build(exports, save_root, slot, out):
    records = {p.stem: read_json(p) for p in (slot / "dresses").glob("*.json")}
    commissions = {}
    for run_path in (slot / "runs").glob("*.json"):
        run = read_json(run_path)
        for commission in run["completedQuests"] + run["activeCommissions"]:
            commissions[commission["id"]] = commission
    if not records:
        raise SystemExit(f"No dress records in {slot}")
    # Include other profiles' thumbnails as competing candidates.
    thumbnails = defaultdict(list)
    for path in [*(save_root / "thumbnails").glob("*.png"), *slot.rglob("*.png")]:
        thumbnails[path.stem].append(pixels(path))

    matched = defaultdict(list)
    for path in sorted(exports.glob("*.png")):
        sample = pixels(path)
        ranked = sorted(
            (min(float(np.abs(sample - thumb).mean()) for thumb in variants), key)
            for key, variants in thumbnails.items()
        )
        if not ranked:
            raise SystemExit(f"No saved thumbnails found for {slot}")
        score, best = ranked[0]
        runner_up = ranked[1][0] if len(ranked) > 1 else float("inf")
        key = ALTERNATES.get(path.stem)
        if key is None and score <= 4 and runner_up - score >= 1:
            key = best
        if key in records:
            matched[key].append(path)
        else:
            status = "Other profile" if key else "Unmatched"
            print(f"{status}\t{path.name}\t{score:.2f}")

    out.mkdir(parents=True, exist_ok=True)
    catalogue = []
    for key, photos in matched.items():
        photos.sort(key=photo_date, reverse=True)
        primary = photos[0]
        title = TITLES.get(primary.stem.rsplit("_", 1)[-1])
        item = describe(records[key], commissions.get(key, {}), title)
        item["id"] = key[:10]
        item["exported"] = photo_date(primary).date().isoformat()
        item["photos"] = [
            images_for(path, f"{item['id']}-{hashlib.sha256(path.stem.encode()).hexdigest()[:8]}", out)
            for path in photos
        ]
        catalogue.append(item)

    catalogue.sort(key=lambda item: item["exported"], reverse=True)
    for name in FEATURED:
        for item in catalogue:
            if item["title"] == name:
                item["feature"] = FEATURED.index(name)
    payload = json.dumps(catalogue, indent=2, ensure_ascii=False)
    (out / "catalogue.js").write_text(f"const dresses = {payload};\n", encoding="utf-8")
    live_images = {name for item in catalogue for photo in item["photos"] for name in photo.values()}
    for image in out.glob("look-*.webp"):
        if image.relative_to(out).as_posix() not in live_images:
            image.unlink()
    print(f"{len(catalogue)} dresses, {sum(len(x['photos']) for x in catalogue)} photos")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path)
    parser.add_argument("save_root", type=Path)
    parser.add_argument("--slot", type=Path, help="Path to the confirmed player1 slot")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent,
                        help="Directory containing the static site")
    args = parser.parse_args()
    slot = args.slot
    if slot is None:
        slots = list((args.save_root / "saves").glob("*/slot1"))
        if len(slots) != 1:
            parser.error("Specify --slot when there is no unique slot1")
        slot = slots[0]
    build(args.exports, args.save_root, slot, args.output)


if __name__ == "__main__":
    main()
