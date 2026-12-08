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


def card_score(category, weapon, major=(), minor=(), avoid=()):
    """Score one card. Minor points stay within a ten-point class band."""
    major, minor, avoid = set(major), set(minor), set(avoid)
    if category not in PRIORITY:
        return None
    if category != "new_weapon":
        return {"purple": 40, "combo": 30, "chain": 20, "ordinary": 10}[category]
    if weapon is None:
        return 0 if major else 15
    keys = weapon_keys(weapon)
    if keys & avoid:
        return -100
    if keys & major:
        return 50 + min(9, len(keys & minor))
    return 0


def choose_identified(entries, major=(), minor=(), avoid=()):
    """Choose the highest-scoring card. Equal scores keep the leftmost card."""
    scores = [card_score(category, weapon, major, minor, avoid) for category, weapon in entries]
    if None in scores:
        return None
    best = max(scores)
    return scores.index(best)
