# Phase 6 Interaction

> This document defines the basic interaction for Phase 6. It is intentionally smaller than
> a full product contract. Technical implementation choices remain open.

## Goal

The Android app runs on the target phone without a computer, USB cable, or USB or wireless
debugging during normal use. The user controls one Galaxy Defense battle at a time through a
persistent floating ball and a small debug panel.

## Floating ball

- The app home screen owns the master switch for the floating ball.
- After the required permissions are granted and the switch is enabled, the ball appears. App
  installation or permission changes never start a run automatically.
- Tapping the ball opens or collapses the debug panel. Collapsing the panel does not stop a run.
- Closing the floating ball stops the current run and hides the ball. The user can enable it
  again from the app home screen.
- The ball remains available while the feature is enabled, but it never authorizes game
  actions when Galaxy Defense is not in the foreground or the screen is locked.

## Start and stop

- The user leaves Galaxy Defense on the battle-ready screen and taps Start in the panel.
- Start is valid only on the battle-ready screen. If the game is already in a battle, the app
  tells the user to return to the battle-ready screen.
- One Start action runs one battle. After a confirmed win or loss, the app stops automation and
  leaves the result screen visible. The user returns to the battle-ready screen and taps Start
  again for the next battle.
- Stop ends automation immediately and leaves the floating ball available. The panel shows the
  stopped state.
- If the user opens another app or locks the screen, automation stops without taking further
  game actions. Returning to Galaxy Defense does not resume the same battle; the user finishes
  that battle manually and starts the next one from the battle-ready screen.

## Panel feedback

The panel contains only the controls and feedback needed during a run:

- Start and Stop
- Current state: idle, running, waiting for recognition, or stopped
- The current result or stop reason, including battle won, battle lost, or stamina shortage
- The three most recent key events

Full run records remain separate from the small panel.

## Automation scope

The Android app carries over the existing behavior for:

- Three-card scoring and selection
- Five-card draws and reward claims
- Weapon and stage preferences
- Battle result detection
- Stamina-shortage exit
- Key run records

Unknown screens remain a wait state and must not trigger a tap. Four-card draws remain deferred.

## Acceptance scenarios

On the Samsung Galaxy S23 Ultra running Android 16, with debugging disabled:

1. Enable the floating ball from the app home screen, start a run, and collapse the panel.
   Verify that collapsing does not stop the active run.
2. Start from the battle-ready screen and verify one complete run, including the result and run
   record.
3. Verify three-card selection, five-card draws and reward claims, and stage preferences. Use
   separate battles when one battle does not cover every flow.
4. Verify both battle-won and battle-lost results, or record an uncovered result as deferred.
5. Verify Stop, closing the floating ball, stamina shortage, switching apps, and locking the
   screen. In each case, confirm that no further game action is taken.
6. Compare recognition and selection results with the existing Python scripts and screenshot
   samples.
