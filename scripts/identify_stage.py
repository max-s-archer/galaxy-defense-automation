"""Read the mode and stage number from a saved battle-start screenshot."""

import argparse
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from detect_screen import detect
from identify_weapons import ocr_engine


MODES = {"normal": "normal", "elite": "elite", "普通": "normal", "精英": "elite"}
ROOT = Path(__file__).parents[1]


def read_stage(image):
    """Return ``(mode, number)`` or ``None`` when the title is not exact."""
    if detect(image) != "battle_ready":
        return None
    frame = cv2.resize(image, (466, 1000), interpolation=cv2.INTER_AREA)
    crop = cv2.resize(frame[120:165, 140:330], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    result, _ = ocr_engine()(crop)
    title = " ".join(item[1] for item in result or [])
    match = re.fullmatch(r"(normal stage|elite stage|普通關卡|精英關卡) ?(\d+)", title.strip(), re.I)
    if not match:
        return None
    label = match.group(1).casefold().split()[0]
    mode = MODES[label]
    selected = "normal" if _selected_mode(frame) else "elite"
    if mode != selected:
        return None
    return mode, int(match.group(2))


def stage_preferences(mode, number):
    """Return major, minor, and avoid lists, or ``None`` when no entry exists."""
    data = json.loads((ROOT / "data" / "stages.json").read_text())
    for item in data["stages"]:
        if item["mode"] == mode and item["number"] == number:
            major = list(item.get("major", item.get("prefer", ())))
            return major, list(item.get("minor", ())), list(item["avoid"])
    return None


def resolve_preferences(stage, command_prefer=(), command_avoid=()):
    """Return effective score bands and the one-line decision."""
    label = "unknown" if stage is None else f"{stage[0]} {stage[1]}"
    if command_prefer or command_avoid:
        return list(command_prefer), [], list(command_avoid), (
            f"{label}: command preferences override stage rules")
    if stage is None:
        return [], [], [], "stage unknown: no stage preference"
    rule = stage_preferences(*stage)
    if not rule or not (rule[0] or rule[1] or rule[2]):
        return [], [], [], f"{label}: no stage preference"
    return rule[0], rule[1], rule[2], (
        f"{label}: major {', '.join(rule[0]) or 'none'}; "
        f"minor {', '.join(rule[1]) or 'none'}; avoid {', '.join(rule[2]) or 'none'}")


def _selected_mode(frame):
    """Return whether the left side of the mode toggle is selected."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    left = hsv[178:202, 145:230]
    right = hsv[178:202, 230:320]
    bright = lambda region: ((region[:, :, 2] > 90) & (region[:, :, 1] > 40)).mean()
    return bright(left) > bright(right)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        data = np.frombuffer(args.image.read_bytes(), dtype=np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
        if image is None:
            raise ValueError("Cannot decode screenshot.")
        stage = read_stage(image)
    except (OSError, ValueError, cv2.error) as error:
        parser.exit(1, f"Identification failed: {error}\n")
    print("unknown" if stage is None else f"{stage[0]} {stage[1]}")


if __name__ == "__main__":
    main()
