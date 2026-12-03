"""Identify English new-weapon titles on a saved three-card screenshot."""

import argparse
import json
import re
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR

from card_selection import classify_cards


ROOT = Path(__file__).parents[1]
CARD_X = (82, 233, 383)


@lru_cache(maxsize=1)
def weapons():
    data = json.loads((ROOT / "data" / "weapons.json").read_text())
    return {item["names"]["en"].casefold(): item for item in data["weapons"]}


def preference_choices():
    """Return damage types and traits accepted by command-line preferences."""
    data = json.loads((ROOT / "data" / "weapons.json").read_text())
    choices = set(data["damage_types"])
    choices.update(trait for weapon in data["weapons"] for trait in weapon.get("traits", ()))
    return sorted(choices)


@lru_cache(maxsize=1)
def ocr_engine():
    return RapidOCR()


def read_title(image, x):
    frame = cv2.resize(image, (466, 1000), interpolation=cv2.INTER_AREA)
    crop = frame[408:470, x - 62:x + 62]
    crop = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    result, _ = ocr_engine()(crop)
    lines = [item[1] for item in result or [] if item[1].casefold() != "new"]
    return " ".join(lines).strip()


def identify(image):
    categories = classify_cards(image)
    found = []
    for category, x in zip(categories, CARD_X):
        if category != "new_weapon":
            found.append((category, None))
            continue
        title = read_title(image, x)
        weapon = weapons().get(re.sub(r"\s+", " ", title).casefold())
        exact = weapon if weapon and weapon["names"]["en"] == title else None
        found.append((category, exact))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        image = cv2.imdecode(np.fromfile(args.image, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Cannot decode screenshot.")
        for index, (category, weapon) in enumerate(identify(image), 1):
            if category != "new_weapon":
                print(f"card {index}: {category}")
            elif weapon is None:
                print(f"card {index}: new_weapon unknown")
            else:
                print(f"card {index}: {weapon['names']['en']} "
                      f"({weapon['id']} / {weapon['damage_type']})")
    except (OSError, ValueError, cv2.error) as error:
        parser.exit(1, f"Identification failed: {error}\n")


if __name__ == "__main__":
    main()
