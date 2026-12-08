"""Capture the current USB device screen and perform one Galaxy Defense action."""

import argparse
import math
import secrets
import subprocess
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from capture_screen import capture_png
from detect_screen import FIVE_CENTERS, detect_with_slots
from card_selection import card_score, choose_identified, classify_cards
from identify_stage import read_stage, resolve_preferences
from identify_weapons import identify, preference_choices


# Centers in the detector's 466 x 1000 portrait layout.
DRAW_STATES = ("five_cards", "five_cards_draw_again")
LOG_DIR = Path(__file__).parents[1] / "logs"


class RunLog:
    """Write one battle's key-path events to the terminal and a log file."""

    def __init__(self):
        self.file = None

    def start(self):
        LOG_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.file = LOG_DIR / f"battle-{stamp}.log"
        self.event("Battle log started")

    def event(self, message):
        print(message, flush=True)
        if self.file is not None:
            with self.file.open("a", encoding="utf-8") as log:
                log.write(message + "\n")

    def stop(self):
        if self.file is not None:
            self.event("Stopped")


def observe():
    image = cv2.imdecode(np.frombuffer(capture_png(), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Cannot decode the device screenshot.")
    state, slots = detect_with_slots(image)
    return state, image, slots


def act(state, image, dry_run, slots, major=(), minor=(), avoid=(), log=None):
    target = None
    if state in DRAW_STATES and slots:
        index = secrets.choice(slots)
        target = FIVE_CENTERS[index]
        message = f"{state}: random card {index + 1}"
    elif state == "five_cards_claim":
        target = (233, 920)
        message = "five_cards_claim"
    elif state == "battle_ready":
        target = (233, 840)
        message = "battle_ready: start"
    if state == "three_cards":
        if major or minor or avoid:
            entries = identify(image)
            index = choose_identified(entries, major, minor, avoid)
        else:
            labels = classify_cards(image)
            entries = [(label, None) for label in labels]
            index = choose_identified(entries)
        labels = []
        for category, weapon in entries:
            label = (f"{category}:{weapon['damage_type']}" if weapon else
                     ("new_weapon:unknown" if category == "new_weapon" else category))
            score = card_score(category, weapon, major, minor, avoid)
            labels.append(f"{label} {score}")
        if index is None:
            message = f"{state}: {', '.join(labels)} -> wait: no tap"
            if log:
                log.event(message)
            else:
                print(message, flush=True)
            return
        target = ((82, 233, 383)[index], 525)
        message = f"{state}: {', '.join(labels)} -> card {index + 1} ({labels[index]})"
    if target is None:
        return
    if log:
        log.event(message)
    else:
        print(message, flush=True)
    height, width = image.shape[:2]
    x = round(target[0] * width / 466)
    y = round(target[1] * height / 1000)
    if dry_run:
        print(f"{state}: would tap ({x}, {y})")
        return
    subprocess.run(["adb", "-d", "shell", "input", "tap", str(x), str(y)],
                   check=True, timeout=10)
    print(f"{state}: sent tap ({x}, {y})")


def poll(interval, dry_run, stop_on_result=False, major=(), minor=(), avoid=(), log=None):
    last_action = None
    wait_frames = 0
    repeats = 0
    previous_state = None
    reported_result = None
    start_sent = False
    active_major, active_minor, active_avoid = list(major), list(minor), list(avoid)
    log = log or RunLog()
    while True:
        state, image, slots = observe()
        if state in ("battle_won", "battle_lost"):
            start_sent = False
            if not major and not minor and not avoid:
                active_major, active_minor, active_avoid = [], [], []
            if state == previous_state and state != reported_result:
                log.event(f"Result: {state}")
                reported_result = state
                if stop_on_result:
                    return
            last_action = None
            repeats = wait_frames = 0
        elif state == "stamina_shortage":
            if state == previous_state:
                log.event("Result: stamina_shortage")
                return
            repeats = wait_frames = 0
        elif state == "battle_ready":
            if not start_sent:
                log.start()
                active_major, active_minor, active_avoid, message = resolve_preferences(
                    read_stage(image), major, avoid)
                log.event(message)
                act(state, image, dry_run, slots, active_major, active_minor, active_avoid, log)
                start_sent = True
            last_action = reported_result = None
            repeats = wait_frames = 0
        elif state not in (*DRAW_STATES, "five_cards_claim", "three_cards"):
            wait_frames += 1
            # A single unrecognized animation frame can interrupt a selection.
            if wait_frames >= 2:
                last_action = None
                reported_result = None
            repeats = 0
        else:
            start_sent = False
            reported_result = None
            wait_frames = 0
            # Back-to-back level-ups can present another choice between polls.
            if state == "three_cards" or state != last_action:
                act(state, image, dry_run, slots, active_major, active_minor, active_avoid, log)
                last_action = state
                repeats = 0
            else:
                repeats += 1
                if repeats == 3:
                    log.event(f"{state}: still visible after 3 checks. Check the phone.")
        previous_state = state
        time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="print the planned action only")
    parser.add_argument("--loop", action="store_true", help="poll until Ctrl+C")
    parser.add_argument("--stop-on-result", action="store_true",
                        help="exit polling after two matching battle results")
    parser.add_argument("--interval", type=float, default=2, help="seconds between checks")
    parser.add_argument("--prefer", action="append", default=[], choices=preference_choices(),
                        help="raise matching new weapons; repeatable")
    parser.add_argument("--minor", action="append", default=[], choices=preference_choices(),
                        help="add one point within the matching weapon band; repeatable")
    parser.add_argument("--avoid", action="append", default=[], choices=preference_choices(),
                        help="lower matching new weapons; repeatable")
    args = parser.parse_args()
    major, minor, avoid = args.prefer, args.minor, args.avoid
    overlap = (set(major) & set(minor)) | (set(major) & set(avoid)) | (set(minor) & set(avoid))
    if overlap:
        parser.error("a preference value cannot be repeated across score bands")
    if args.stop_on_result and not args.loop:
        parser.error("--stop-on-result requires --loop")
    if not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("--interval must be a finite positive number")
    try:
        if args.loop:
            battle_log = RunLog()
            try:
                poll(args.interval, args.dry_run, args.stop_on_result, major, minor, avoid, battle_log)
            except KeyboardInterrupt:
                battle_log.stop()
        else:
            state, image, slots = observe()
            act(state, image, args.dry_run, slots, major, minor, avoid)
    except KeyboardInterrupt:
        print("Stopped.")
    except (OSError, ValueError, subprocess.SubprocessError, cv2.error) as error:
        parser.exit(1, f"Step failed: {error}\n")


if __name__ == "__main__":
    main()
