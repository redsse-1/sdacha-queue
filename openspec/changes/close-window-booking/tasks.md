# Tasks

Stages go in this order; one stage — one agent task. The evidence is what the agent shows before the
next stage starts.

## 1. Owner decisions (a human, not an agent)
- [ ] 1.1 Answer every question marked «blocks `close-window-booking`» in `docs/product/owner-decisions.md`: write a D-NN, strike the question through
- [ ] 1.2 Extend the delta with scenarios for the answers. Evidence: `check_refs.py`, `openspec validate --strict`

## 2. Design
- [ ] 2.1 Mockups in `design/screens/student.html` (closed, next to cancelled) and `teacher-day.html` (close, reopen, reason field). Evidence: `npm run shoot`, `check_contrast.py`
- [ ] 2.2 Move the rows from `design/state-map.md` §7 to §1, §3 and §4

## 3. Contract
- [ ] 3.1 Operations, the window state and reason, the new `ErrorCode` with its basis (D-22), D-22 in the basis of `REASON_REQUIRED`, `info.version`. Evidence: `redocly lint`, `check_refs.py`
- [ ] 3.2 Regenerate the models and the client

## 4. Backend
- [ ] 4.1 Scenario tests from the delta. Evidence: a red run before the implementation
- [ ] 4.2 The rule in `rules.booking_block` only, so that the flag and `createBooking` agree
- [ ] 4.3 Storage, the operations, and every place that reads `windows.status`; an existing `demo.db` still opens

## 5. Frontend
- [ ] 5.1 Student: the window header and slots per the state map. Evidence: a vitest case per new row
- [ ] 5.2 Teacher: close and reopen from the day schedule
- [ ] 5.3 e2e: close → the student sees the reason and cannot book → reopen → the student books

## 6. Documentation
- [ ] 6.1 `docs/help/help-01.md`, a help article for a student, PRD §4–5
