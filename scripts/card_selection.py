"""Shared three-card classification and damage-preference ordering."""

import cv2
import numpy as np


PRIORITY = ("purple", "combo", "chain", "new_weapon", "ordinary")
DAMAGE_TYPES = {"physical", "energy", "force-field", "fire", "electric"}


def classify_cards(image):
    frame = cv2.resize(image, (466, 1000), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    teal = cv2.inRange(hsv, (75, 50, 45), (105, 255, 255))
    purple = cv2.inRange(hsv, (118, 45, 45), (155, 255, 255))
    bright_teal = cv2.inRange(hsv, (75, 50, 161), (105, 255, 255))

    def coverage(region):
        return cv2.countNonZero(region) / region.size

    def classify(x):
        title = np.s_[426:449, x - 50:x + 50]
        if coverage(purple[title]) > 0.6:
            return "purple"
        if coverage(teal[title]) < 0.6:
            return "unknown"
        badge = coverage(teal[652:665, x - 42:x + 42])
        if badge < 0.15:
            new_label = coverage(bright_teal[458:470, x - 64:x - 51])
            if new_label > 0.28:
                return "new_weapon"
            return "ordinary" if new_label < 0.13 else "unknown"
        if badge < 0.65:
            return "unknown"
        tiles = [coverage(teal[679:717, x + offset:x + offset + 37]) for offset in (-50, 13)]
        if min(tiles) > 0.35:
            return "combo"
        if max(tiles) < 0.15:
            return "chain"
        return "unknown"

    return [classify(x) for x in (82, 233, 383)]


def weapon_keys(weapon):
    """Return a weapon's damage type and intrinsic traits."""
    return {weapon["damage_type"], *weapon.get("traits", ())}


def choose_identified(entries, prefer=(), avoid=()):
    """Choose from (category, weapon) entries without changing fixed card classes."""
    prefer, avoid = set(prefer), set(avoid)
    ranks = []
    for category, weapon in entries:
        if category not in PRIORITY:
            return None
        if category != "new_weapon":
            ranks.append({"purple": 1, "combo": 2, "chain": 3, "ordinary": 5}[category])
            continue
        if weapon is None:
            # Keep the normal new-weapon rank unless a preference requires known weapon data.
            ranks.append(6 if prefer else 4)
            continue
        keys = weapon_keys(weapon)
        if keys & avoid:
            ranks.append(7)
        elif prefer and not keys & prefer:
            ranks.append(6)
        elif keys & prefer:
            ranks.append(0)
        else:
            ranks.append(4)
    return min(range(len(ranks)), key=lambda index: (ranks[index], index))
