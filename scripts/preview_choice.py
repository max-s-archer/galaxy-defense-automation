"""Preview a three-card choice from a screenshot or a single live USB frame."""

import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np

from capture_screen import capture_png
from card_selection import choose_identified, classify_cards
from detect_screen import detect
from identify_weapons import identify, preference_choices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("image", nargs="?", type=Path)
    source.add_argument("--live", action="store_true", help="preview the phone without tapping")
    parser.add_argument("--prefer", action="append", default=[], choices=preference_choices())
    parser.add_argument("--avoid", action="append", default=[], choices=preference_choices())
    args = parser.parse_args()
    if set(args.prefer) & set(args.avoid):
        parser.error("a preference value cannot be both preferred and avoided")
    try:
        raw = capture_png() if args.live else args.image.read_bytes()
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR) if raw else None
        if image is None:
            raise ValueError("Cannot decode screenshot.")
        state = detect(image)
        if state != "three_cards":
            print(f"{state}: no three-card choice")
            return
        entries = identify(image) if args.prefer or args.avoid else [
            (category, None) for category in classify_cards(image)]
        index = choose_identified(entries, args.prefer, args.avoid)
        labels = [f"{category}:{weapon['damage_type']}" if weapon else category
                  for category, weapon in entries]
        choice = "wait" if index is None else f"card {index + 1} ({labels[index]})"
        print(f"three_cards: {', '.join(labels)} -> {choice}")
    except (ValueError, OSError, subprocess.SubprocessError, cv2.error) as error:
        parser.exit(1, f"Preview failed: {error}\n")


if __name__ == "__main__":
    main()
