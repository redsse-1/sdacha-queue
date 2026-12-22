# Owner decisions

The product owner's answers to the analyst's questions (interview of 30.11.2026). These are
**decisions, not laws of nature**: any of them can be revisited, but that changes the reglament
(`docs/reglament/`), the specs (`openspec/specs/`) and the contract (`api/openapi.yaml`). The
reglament is the norm for booking and cancellation; this file explains why the reglament is the way
it is.

In the course case the owner's answers were written by an agent acting as the owner and approved by
the course author.

- **D-01. When do self-booking and self-cancellation close?** You can book and cancel if there are
  **at least 2 hours** before the slot starts. Exactly two hours — allowed. Later — only through a
  teacher or an assistant. Why: the student needs time to prepare and a freed slot should go to
  someone else. The boundary is inclusive so that the rule reads as "at least 2 hours".
- **D-02. How many no-shows before self-booking is closed?** Two or more no-shows in the course —
  self-booking is closed. A teacher can still book such a student. A no-show after the closing time
  does not close anything beyond what is already closed.
- **D-03. What happens to the no-show counter after a reset?** After a teacher resets the counter the
  student can book themselves again. A repeated no-show starts the counter from one.
- **D-04. Can a student hold two bookings in one window?** Yes, if they are for different assignments
  — for example, HW-3 and Lab 2. One assignment — one active booking.
- **D-05. What takes priority: a new booking or a cancellation?** No conflict: a slot can hold one
  active booking. A student cannot book a slot they already hold; they cancel and book another.
- **D-06. Slot length?** 15 minutes by default; the teacher can set another length when creating the
  window, as long as it divides the window length evenly.
- **D-07. Can an assistant open a window?** No, only a teacher. An assistant hosts in a window opened
  by a teacher.
- **D-08. Does a teacher see other people's windows?** Yes, all of them and their day schedules. An
  assistant sees only the windows where they are the host.
- **D-09. Can a student see who booked a slot?** No. They see only that the slot is taken and their
  own bookings. Administrators see names.
- **D-10. Does a student see a cancelled window?** Yes, marked "Window cancelled": the record of the
  cancellation stays — the student knows why the slot disappeared.
- **D-11. Can a teacher cancel someone else's window?** Yes, any window: the teacher answers for the
  schedule.
- **D-12. How does a student sign in?** For the prototype, choosing from a list of users. Real
  authorisation — a later release.
- **D-13. Is there a waiting list?** No, out of MVP scope. Want a slot that is taken — watch for a
  free one after a cancellation.
- **D-14. Is there an appointment for retaking?** No, a retake goes through the same record: an
  assignment, a window and a slot opened at the regular hours.
- **D-15. What if a student booked a slot and simply does not come?** After the slot starts, the host
  marks "No-show". The counter grows; at two no-shows self-booking is closed.
- **D-16. Can a teacher come without a window?** No. Any appointment goes through a window opened in
  advance: the windows are the schedule that students see.
- **D-17. Is there an automatic reminder?** No, a later release. A reminder without a notification
  channel would mislead the student.
- **D-18. Is there two-factor authentication?** No, not needed for the prototype (see D-12).
- **D-19. Does a slot count as past only when attendance is marked?** No — the slot is past from its
  start time (`startsAt`): after that the «one assignment — one active booking» rule no longer
  blocks a new booking.
- **D-20. Can an assistant cancel a booking after marking a no-show?** No. A booking whose attendance
  is marked is not cancelled by anyone (§5.2): otherwise an assistant would correct their own mark by
  cancelling, which only a teacher may do (§5.3).
- **D-21. Can a teacher book a student onto a slot that has already started?** No. A past slot
  (`startsAt ≤ serverNow`) is not booked by anyone, a teacher included: `409 TOO_LATE`. A slot that
  has not started is booked by a teacher at any lead time — the 2-hour threshold (§3.4) applies to
  self-booking only.
- **D-22. Can a teacher close booking for a window without cancelling it?** Yes. A teacher picks a
  specific window and temporarily closes booking, giving a reason; the window itself is not
  cancelled. A student sees the window marked "Booking closed" and the reason, but cannot book its
  slots. This state looks different from a cancelled window, a taken slot and other refusals. After
  the window is reopened, available slots are booked by the regular rules. Bulk closing,
  notifications, approvals and moving bookings are not included. Source: the owner's scenario in the
  December 2026 homework, restated without additions; what it leaves open is listed below.

## Open questions

An agent does not answer these and does not pick a default. «blocks `<change>`» means that the
contract and the code of that change wait for the answer: `tools/ai/pr_checks.py` fails such a PR.
When the owner answers, add a D-NN and strike the question through: `- ~~**Q-NN …~~ Closed by D-NN`.

- **Q-01 (blocks `close-window-booking`). What happens to active bookings when booking is closed?**
  D-22 says only that the window is not cancelled. Do they stay active, and do self-cancellation
  (§4.1) and attendance (§5.1) work as usual?
- **Q-02 (blocks `close-window-booking`). Can a teacher book a student into a closed window?** D-22
  speaks about the student only; a teacher already bypasses §3.4 and §3.5 (D-21).
- **Q-03 (blocks `close-window-booking`). Who closes and who sees it?** May any teacher close and
  reopen any window, as with cancellation (D-11)? May the assistant who hosts it? Does that assistant
  see the state and the reason in the day schedule?
- **Q-04 (blocks `close-window-booking`). What are the limits of the reason?** Is a blank one refused,
  what is the maximum length (300 characters for a cancellation), can it be changed while booking is
  closed?
- **Q-05 (blocks `close-window-booking`). Which windows can be closed or reopened?** One that has
  started, has passed or is cancelled? What is the answer to closing a closed window and reopening an
  open one? Can a closed window be cancelled?
- **Q-06 (blocks `close-window-booking`). Which refusal wins when several apply?** Today the no-show
  limit is reported before a cancelled window, and a cancelled window before a taken slot. Where does
  closed booking go?
- **Q-07 (blocks `close-window-booking`). Is D-22 enough, or does the reglament need a clause?** §2.4
  says that booking opens immediately after the window is published and names no way to close it.
- **Q-08. Can booking reopen by itself at a set time?** "Temporarily" does not say; D-22 describes only
  reopening by a teacher.
- **Q-09. Is the history of closings kept after reopening?** Related to PRD §7, question 1.
