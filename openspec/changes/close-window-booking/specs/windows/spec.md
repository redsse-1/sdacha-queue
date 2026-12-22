## ADDED Requirements

### Requirement: Closing booking for a window
The system SHALL let a teacher temporarily close booking for one specific window, a reason being mandatory; closing booking MUST NOT cancel the window (owner decision D-22).

#### Scenario: A teacher closes booking
- **GIVEN** an open window with free slots
- **WHEN** the teacher closes booking for it with the reason "Room is being changed"
- **THEN** booking for the window is closed, the reason is stored, and the window is not `cancelled`

#### Scenario: Only the chosen window is closed
- **GIVEN** two open windows on the same day
- **WHEN** the teacher closes booking for the first one
- **THEN** the slots of the second window have the same `bookable` and `blockReason` as before

#### Scenario: Closing without a reason
- **GIVEN** an open window
- **WHEN** the teacher closes booking without a reason
- **THEN** the response is `422 REASON_REQUIRED`, and booking stays open

#### Scenario: A student cannot close booking
- **GIVEN** a student
- **WHEN** they try to close booking for a window
- **THEN** the response is `403 FORBIDDEN`, and booking stays open

#### Scenario: The window stays in the teacher's day schedule
- **GIVEN** the teacher has closed booking for a window
- **WHEN** the teacher calls `getDaySchedule` for that day
- **THEN** the slots of the window are still in the response

### Requirement: A window with closed booking is visible to a student
The system SHALL keep returning a window with closed booking and its slots in `listWindows`, together with the closed state and the reason; the state MUST be distinguishable from a cancelled window, a taken slot and any other booking refusal (owner decision D-22).

#### Scenario: A student sees the state and the reason
- **GIVEN** the teacher closed booking with the reason "Room is being changed"
- **WHEN** a student calls `listWindows`
- **THEN** the window is present with its slots, is not `cancelled`, and carries the closed state and the reason "Room is being changed"

#### Scenario: An otherwise bookable slot
- **GIVEN** a free slot the student could book, and the teacher has closed booking for its window
- **WHEN** the student calls `listWindows` and then, at the same moment, `createBooking` for that slot
- **THEN** the slot has `bookable = false`, `createBooking` refuses with the code equal to `blockReason`, no booking is created, and the code is none of `WINDOW_CANCELLED`, `SLOT_TAKEN`, `TOO_LATE`, `NO_SHOW_LIMIT`

#### Scenario: Booking is closed while the student is choosing
- **GIVEN** the student loaded the windows while booking was open, and then the teacher closed it
- **WHEN** the student books a slot of that window
- **THEN** the booking is refused with the same code, and no booking is created

### Requirement: Reopening booking for a window
The system SHALL let a teacher reopen booking for a window; after that, slot availability MUST be decided by the regular booking rules only (owner decision D-22; REG-QUEUE-2 §3.2–3.5).

#### Scenario: A slot is available again
- **GIVEN** booking for the window is closed and a free slot starts in 3 hours
- **WHEN** the teacher reopens booking and a student without restrictions books the slot
- **THEN** the response is `201`

#### Scenario: Reopening does not bypass the threshold
- **GIVEN** server time 12:00:01Z, booking for the window is closed, and its free slot starts at 14:00:00Z
- **WHEN** the teacher reopens booking and a student books the slot
- **THEN** the response is `409 TOO_LATE` (REG-QUEUE-2 §3.4)
