# Galaxy Defense Automation

[简体中文](README.zh-CN.md)

A planned Python tool for automating repeated card selections in Galaxy Defense.
The initial target device is a Samsung Galaxy S23 Ultra running Android 16.

## Phase 1

The tool will recognize two card selection screens and choose by position. Card names,
descriptions, and effects do not affect the choice.

- **Three cards:** Tap the first card once. The game returns to battle automatically.
- **Five cards:** Draw a random face-down card. If prompted to draw again, choose a remaining
  face-down card at random. Each eligible slot is equally likely. Tap the gold "獲得" button
  when all required draws are complete to resume battle.

During battle or on an unrecognized screen, the tool waits without tapping.

## Phase 2: three-card priority

On the three-card upgrade screen, choose the highest-priority card available.
The priority order is highest first.

1. Purple card
2. Combination skill card (組合卡)
3. Chain skill card (連鎖卡)
4. New weapon card (新)
5. Ordinary card

If multiple cards share the highest priority, choose the leftmost of those cards.

Preview the choice with `scripts/preview_choice.py IMAGE` or `scripts/preview_choice.py --live`
using the project Python environment. Both modes report the categories from left to right
without tapping. Both single-step and polling commands apply the same choice to the current
frame. A card marked `新` is classified as a new weapon and ranks above an ordinary card.
If any category is uncertain, neither command taps.

When the phone is on the battle start page, the script recognizes the `開始戰鬥` button as
`battle_ready` and taps it once. It then waits for the battle screen before handling cards.

## Phase 3: damage preferences and challenge results

Phase 3 adds daily damage preferences and challenge-mode failure handling.

Use repeatable command options instead of editing the script for each daily rule. For a day
that boosts physical damage and reduces electric damage:

```sh
.venv/bin/python scripts/run_step.py --loop --prefer physical --avoid electric
```

The damage types are `physical`, `energy`, `force-field`, `fire`, and `electric`.
The local weapon database maps unlocked English weapon names to these types. Offline
identification is available before the live preference options:

```sh
.venv/bin/python scripts/identify_weapons.py samples/battle_three_cards_1_en.png
```

The command reads titles only on cards marked New and matches them exactly. A skill card is
not treated as a weapon merely because its title contains a weapon name. An unreadable new
weapon is reported as `unknown`.

`--prefer` and `--avoid` accept the five damage types and weapon traits such as `drone`,
`explosion`, `piercing`, and `summon`. They may be repeated. A weapon matching any preferred
value is chosen ahead of every other card class when offered. If none is offered, other new
weapons rank below ordinary cards instead of being selected as substitutes. Avoided values
outrank preferred values.

The challenge-failure screen is recognized as `battle_lost`, including its single Back button.
After two consecutive confirmations, `--stop-on-result` exits. The challenge-victory screen is
recognized as `battle_won`; it has the gold victory title and one Back button.

## Phase 4: stage preferences

Phase 4 reads the stage number on a normal or elite battle-start screen and applies preferences
maintained by the author. Challenge mode continues to use only the current command options.

Stage rules stay in a separate local file. `data/weapons.json` remains the weapon database.
Each entry records `normal` or `elite`, the stage number, and repeatable `prefer` and `avoid`
values. Those values use the existing damage types and weapon traits. The same number can have
different rules in the two modes. An empty file preserves the current behavior.

The number is read only after the screen is already `battle_ready`. It is not read during battle
or card selection. Each return to the start screen reads the current stage again, so consecutive
stages do not reuse the previous preference. Command options override the stage file, so a daily
bonus can be applied temporarily. A preferred new weapon still outranks every other card class;
when none is offered, other new weapons rank below ordinary cards. Avoided values outrank
preferred values. Preferences do not reorder purple, combination, and chain cards.

If the number cannot be read or the stage has no entry, the script starts the battle without
guessing a preference and without stopping. Phase 4 does not select stages, navigate the stage
map, calculate damage or card value, or add challenge stages to the stage file.

Saved normal and elite start screens identify both the mode and stage number. Offline
identification is available before the live preference lookup:

```sh
.venv/bin/python scripts/identify_stage.py samples/battle_ready_normal_15_en.png
```

The command prints `normal 15` or `elite 8` when the title and selected mode agree. It prints
`unknown` for any other screen, including challenge mode. It does not tap.

During `--loop`, each new battle-start screen reads `data/stages.json`. Normal stage 14 prefers
`physical`, `fire`, and `energy`, and avoids `electric`. Empty entries do not change card
priority. Command options replace the saved rule for that run. Start polling on the stage screen
so the rule is known before the first card choice. Challenge mode never matches this file.

## Phase 5: run records

The first step records the key path of one battle. It does not change card priority or add new
exits.

The terminal omits polling heartbeats and repeated waits. It keeps the battle start, the active
preferences, each three-card choice, each five-card draw and claim, and the battle result or a
manual stop. The same events are written to one log file for that battle.

Two consecutive stamina-purchase screens exit immediately, even without `--stop-on-result`.
The script records `Result: stamina_shortage` and does not tap the popup. This exit passed
device testing.

Log files go in `logs/`. The directory is ignored by Git and is not used for screenshots, so it
does not store the player name or resource counts. A new battle start creates another log file.
Card scores use fixed ten-point bands: a matching new weapon scores 50, purple 40, combination
30, chain 20, and ordinary 10. A new weapon that misses the requested values scores 0. An avoided
weapon scores -100. `--minor` adds one point inside the current band and cannot cross into the
next band. Equal scores still choose the leftmost card. Existing `prefer` values are major
preferences, so current stage behavior stays unchanged. Skill-card content is not scored yet.

## Phase 6 - Standalone Android app

**Draft for author review.** Deliver an installable APK that runs on the phone without a
computer, USB cable, or USB or wireless debugging during normal use. The initial validation
target is the Samsung Galaxy S23 Ultra running Android 16. The repository root will be the
Android project root. The existing Python tools and screenshot samples serve as a regression
reference.

### On-device flow

1. Open Galaxy Defense and leave it on the battle-ready screen. After the app is installed and its required permissions are granted, the floating ball appears. The app must not start a run on installation or permission changes.
2. Tap the persistent floating ball to open a small debug panel with Start, Stop, the current
   run status, and recent run events.
3. Tap Start in the panel. The app recognizes the battle-ready screen and presses the game's
   Start Battle button. During battle, it applies the existing selection rules as supported
   screens appear. Collapsing the panel keeps the current run active. Stop ends the run and
   keeps the ball available for a later start. The detailed controls for closing the ball are
   to be decided; closing it must not leave an active run without a visible status indicator.

### Scope and acceptance

- Carry over three-card scoring, five-card draws and reward claims, weapon and stage
  preferences, battle result detection, the stamina-shortage exit, and key run records.
  Four-card draws are deferred.
- Preserve the wait behavior on unrecognized screens. Do not take game actions while Galaxy
  Defense is not in the foreground, including when another app is open or the screen is locked.
  Returning to the game requires a new Start action. After Stop, the app stops taking game
  actions and shows the stopped status in the panel.
- On the target device, with debugging disabled, verify a full run from the battle-ready
  screen through the result, including the floating controls and run record. Verify manual
  Stop and the stamina-shortage exit separately. Verify three-card selection, five-card draws
  and reward claims, and saved stage preferences in actual runs; use different runs when one
  run does not cover them. Verify both battle_won and battle_lost, or explicitly defer any
  uncovered result. Use existing screenshot samples to compare recognition and selection with
  the desktop scripts.
- The default behavior after a result (stop or stay ready for the next battle), the detailed
  debug panel contents, and technical choices are to be decided.

## Project status

Phase 1 has passed device validation. Phase 2 is in progress. The author completed a full
battle on the target device using priority selection. Combination cards have been checked
in screenshot replay; live selection of that category is not yet confirmed. New weapon
recognition and automatic battle start are ready for device testing. Phase 3 is complete.
Phase 4 is complete. Stage identification and saved preferences passed device testing,
including consecutive stages and elite stages. Command overrides are verified offline.
Phase 5 is complete. Key-path records, the stamina exit, and card scoring passed device testing.
Phase 6 is a draft awaiting author review. Implementation has yet to begin.

## Capture one screenshot

On macOS, install Python 3.7 or later and Android SDK Platform-Tools. Enable USB debugging on
the phone, connect it by USB, unlock it, and accept the debugging prompt. If using the default
Android Studio SDK location, add ADB to the current zsh session:

```sh
export PATH="$HOME/Library/Android/sdk/platform-tools:$PATH"
```

From the repository root, open the game on the phone and run:

```sh
adb devices -l
python3 scripts/capture_screen.py battle.png
```

Check that the phone is listed as `device`. Open `battle.png` in Preview and verify the full
game screen is visible, correctly oriented, and legible. Change the screen and capture again
using a fresh filename. Each invocation saves the original PNG and preserves existing files.
To verify failure handling, disconnect USB and run the script with another fresh filename.
Expect a nonzero exit status and no output file.

## Detect the screen offline

From the repository root, create a Python environment and classify a saved portrait screenshot.
On macOS (zsh):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/detect_screen.py battle_three_cards.png
```

On Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\detect_screen.py battle_three_cards.png
```

Supply your own screenshot path. The detector uses the portrait layout observed on the S23 Ultra.

| Output | Screen |
| --- | --- |
| `three_cards` | Three face-up upgrade choices |
| `battle_ready` | Stage selection with the active Start Battle button |
| `five_cards` | Five face-down cards ready to draw |
| `five_cards_draw_again` | First card revealed and the game prompts for another draw |
| `five_cards_claim` | All required draws complete and the gold claim button visible |
| `battle_won` | Challenge completed, showing rewards and damage statistics |
| `battle_lost` | Challenge failed, showing rewards and damage statistics |
| `wait` | Battle or an unrecognized layout |

## Run one step on the phone

Connect the USB device and open Galaxy Defense. From the same Python environment, preview
the action for the current screen, then run one live step (macOS, zsh):

```sh
.venv/bin/python scripts/run_step.py --dry-run
.venv/bin/python scripts/run_step.py
```

On Windows (PowerShell), use `.\.venv\Scripts\python.exe scripts\run_step.py` with the same
options. Each invocation captures a fresh frame. On the three-card screen, verify that a live
step selects the reported card and battle resumes. Run again during battle and expect `wait: no tap`.
For five cards, run once per action: draw a random card, draw another face-down card if
prompted, and tap the claim button when it appears.

## Poll during battle

On macOS, start the game and run `.venv/bin/python scripts/run_step.py --loop`.
On Windows PowerShell, run `.\.venv\Scripts\python.exe scripts\run_step.py --loop`.
Press Ctrl+C to stop polling.

### Polling options

| Option | Default | When to use it |
| --- | --- | --- |
| `--interval SECONDS` | `2` | Set the delay after each check. Use `--loop --interval 1` for a one-second delay. |
| `--dry-run` | Off | Use `--loop --dry-run` to see which actions the script would take. |
| `--stop-on-result` | Off | Use `--loop --stop-on-result` to exit after one confirmed win or loss. |

Two consecutive checks showing the same outcome confirm the result. The terminal prints
`Result: battle_won` or `Result: battle_lost` once for that result screen. By default, polling
continues so you can manually start another battle. With `--stop-on-result`, the Python process
exits successfully and the phone stays on the result screen. This also applies in dry-run mode.

Each poll showing three recognized upgrade cards taps the preferred card once, even on consecutive level-ups.
For five-card screens, each new selection state triggers its corresponding action once. If that
state persists for three further checks, the loop prints a reminder and keeps observing. Two
consecutive `wait` results allow the same five-card state to trigger a fresh action.
A capture or tap error stops the loop.

## Repository

- [Agent instructions](AGENTS.md)
- [Apache License 2.0](LICENSE)
