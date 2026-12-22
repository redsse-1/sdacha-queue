# close-window-booking — a teacher temporarily closes booking for one window

> Proposal only, not implemented. Implementation is blocked by the questions marked
> «blocks `close-window-booking`» in `docs/product/owner-decisions.md`.

## Why

A teacher sometimes needs to stop new bookings in one window without cancelling it. Today the only
tool is `cancelWindow`, which cancels the window and all of its active bookings (REG-QUEUE-2 §2.5).
The owner has decided that a separate, reversible state is needed (D-22).

## What Changes

- A teacher closes booking for one window with a reason and reopens it later. The window stays
  uncancelled.
- A student sees the window, the state "Booking closed" and the reason, and cannot book its slots.
  The refusal has its own error code: none of the existing codes describes this state.
- After reopening, the regular booking rules apply again.

The names of the operations, fields and the error code are chosen in the contract step, not here.

## Impact

- Specification `windows` (the delta in this change).
- Design: `design/state-map.md` §7 holds the proposed state; the mockups do not show it yet.
- Contract: two operations or one, the window state and reason, one new `ErrorCode`, a new
  `info.version`.
- Backend: `rules.booking_block`, `service`, the `windows` table.
- Frontend: the window header for a student; the day schedule gets its first window-level action.
- Documentation: `docs/help/help-01.md` (booking opens at once, §2.4), PRD §4–5.

## Known traps

Each one was checked against the code; the current tests do not catch the first two.

1. **A third value of `Window.status`.** `service.day_schedule` selects `w.status = 'open'`, so a
   window with any other status disappears from the teacher's schedule and cannot be reopened there.
   `rules.booking_block` knows only `window_cancelled`, so its slots stay bookable.
   `Student.tsx` draws every status except `cancelled` as an ordinary window.
2. **Copying `cancelWindow`.** `CancelRequest.reason` is optional in the contract and the handler
   drops it: the reason would be lost. The open change `keep-window-cancel-reason` is about that
   field; the closing reason is a different fact and must not share a field with it.
3. **The caption "Booking closed" is already used** by the slot variant `closed`, with the legend
   "Less than 2 hours to the start" (`design/state-map.md` §1).
4. **An existing database.** `windows.status` has a `CHECK`, and the tables are created with
   `CREATE TABLE IF NOT EXISTS`: a changed schema does not reach an existing `demo.db`.

## Out of scope

Bulk closing, notifications, approvals, moving bookings (D-22).
