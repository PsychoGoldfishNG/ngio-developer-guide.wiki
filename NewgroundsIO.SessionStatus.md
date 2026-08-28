# SessionStatus

## Namespace:
`NewgroundsIO`

## Overview

The **SessionStatus** object is a model used to represent the current state of a client session. This does NOT model an actual session, merely the results of an `NGIO.checkSession()` call.

The [NGIO](NGIO) `checkSession()` method is itself a wrapper over the API's session machinery.
There's no single gateway call that reports session state. It gets pieced together from the
`App.startSession` and `App.checkSession` components, plus a few flags the client tracks locally,
like whether the passport window is currently open and whether the server has verified the
session yet. `checkSession()` runs whichever of those applies, creates or discards sessions
based on what the server says, throttles repeat polls, and boils every possible outcome down to
one of this model's `status` constants. That's the whole point of both the method and this
model: an app that just calls `NGIO.checkSession()` never has to touch those components or read
a raw gateway response.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **Consistent Response** - This object will provide a consistent response model for the `NGIO.checkSession()` method.

---

## Where it sits

`SessionStatus` is a plain data model: three fields and a status constant, with no behavior of
its own and no `Core` reference. [AppState](NewgroundsIO.AppState) `getSessionStatus()` and
[NGIO](NGIO) `checkSession()` build and populate one. Nothing else in the library consumes it,
since it goes straight back to the caller. Its `user` and `error` fields are typed against the
generated `User` and `Error` models.

Build order: step 5. See [Home: Recommended Build Order](Home#recommended-build-order).
It comes after the generated models in step 4, which it needs for those two field types, but
it's otherwise standalone and lands well before [Core](NewgroundsIO.Core).

---

## Constants 
These are set once and never change.

### UNINITIALIZED
- **Description**: Indicates that a session has not been provided or created yet.
- **Type**: String
- **Value**: uninitialized

### UNVERIFIED
- **Description**: Indicates that we have a session ID, but we have not received verification from the server yet. This can occur before sending a verification request or while waiting for the server response.
- **Type**: String
- **Value**: unverified

### SESSION_ID_PROVIDED
- **Description**: Indicates that a session ID was supplied externally (usually passed in the URL by Newgrounds.com when the app is embedded there) and hasn't been validated with the server yet. Returned by [AppState](NewgroundsIO.AppState) `getSessionStatus()` when the session is pre-authenticated and has no user attached.
- **Type**: String
- **Value**: session-id-provided

> This is what lets an app skip the login prompt when it's running directly on Newgrounds. The
> host already authenticated the player, so there's nothing left to ask them. Don't confuse it
> with `UNVERIFIED`, which means *we* created or restored the id ourselves and still need the
> server to confirm it. See `isPreauthenticated()` on the Session model.

### NOT_LOGGED_IN
- **Description**: Indicates that a session has been created, but is not attached to a user login yet.
- **Type**: String
- **Value**: not-logged-in

### WAITING_FOR_PASSPORT
- **Description**: Indicates that a login window has been opened and we are waiting for the user to complete the login process.
- **Type**: String
- **Value**: waiting-for-passport

### LOGGED_IN 
- **Description**: Indicates that a session has been created and attached to a user login.
- **Type**: String
- **Value**: logged-in

### LOGIN_CANCELLED 
- **Description**: Indicates that the user cancelled their client session.
- **Type**: String
- **Value**: login-cancelled

### EXPIRED
- **Description**: Indicates the current session ID is expired.
- **Type**: String
- **Value**: expired

> **Which condition actually produces this.** The server signals a dead session in two different
> ways, and only one of them gives you `EXPIRED`:
>
> - **The session object comes back with `expired: true`.** The server still recognizes this
>   session, and is retiring it. That's the case that maps to `EXPIRED`, and it's what
>   [AppState](NewgroundsIO.AppState) `getSessionStatus()` reports.
> - **A component fails with error `104`.** The server doesn't recognize the id at all any more,
>   whether it's invalid or expired. `checkSession()` should **not** surface this as a status.
>   It discards the session and starts a new one, so the caller ends up with `NOT_LOGGED_IN` for
>   the fresh guest session. See [NGIO](NGIO) `checkSession()`.
>
> If you implement only the first and assume it covers both, `EXPIRED` becomes unreachable in
> practice... a rejected id never sets that flag, it just returns an error.

### ERROR
- **Description**: Indicates there has been an error in using or obtaining a session.
- **Type**: String
- **Value**: error

---

## Public Properties
These properties can be read and modified by other scripts.

### status
- **Description**: The current status of the session. Must be one of the constants defined in this class.
- **Type**: String
- **Default Value**: UNINITIALIZED

### user
- **Description**: A User model attached to the session, or null if no user is attached.
- **Type**: `NewgroundsIO.models.objects.User`
- **Default Value**: null

### error
- **Description**: An Error model detailing any problems with the session, otherwise null.
- **Type**: `NewgroundsIO.models.objects.Error`
- **Default Value**: null

---

## Architecture Notes

### Model Type
This is a **simple data model** that does NOT extend `BaseObject`. It has no `objectType`, `objectName`, or validation methods.

### Creation Context
Instances of `SessionStatus` are created by:
- `NewgroundsIO.AppState.getSessionStatus()` - Creates and populates a SessionStatus snapshot of the current session state
- `NGIO.checkSession()` - Creates and populates a SessionStatus object as part of its session-check flow, using app state and server responses, then returns it to the caller

### Relationship to Session Model
This object represents the **result of checking** a session's status, not the session itself. The actual session data is managed separately in `NGIO.appState.session` as a `NewgroundsIO.models.objects.Session` instance.

---

## Property Usage Guidelines

### Status Constants
The `status` property should always be set to one of the defined constants:
- **UNINITIALIZED** - Initial state, no session exists yet
- **UNVERIFIED** - Session exists but not yet validated with server
- **SESSION_ID_PROVIDED** - Session ID supplied externally (e.g. by a Newgrounds.com embed), not yet validated
- **NOT_LOGGED_IN** - Session validated but no user attached (guest session)
- **WAITING_FOR_PASSPORT** - Transitional state during login flow
- **LOGGED_IN** - Session validated with user attached (normal state)
- **LOGIN_CANCELLED** - Terminal state, user cancelled login
- **EXPIRED** - Terminal state, session no longer valid on server
- **ERROR** - Terminal state, something went wrong

### User Property Expectations
The `user` property should be populated based on status:
- **null** when status is: UNINITIALIZED, UNVERIFIED, SESSION_ID_PROVIDED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT, LOGIN_CANCELLED, EXPIRED, ERROR
- **User instance** when status is: LOGGED_IN

**Note**: The `user` property is only meaningful when `status` is LOGGED_IN. In all other states, it should be null.

#### What `user` holds
A `NewgroundsIO.models.objects.User` **model instance**, never a plain object assembled just for
this snapshot. It's the same `User` already attached to the session
(`NGIO.appState.session.user`), copied across by reference. Its readable fields:
- `id`: integer
- `name`: string
- `supporter`: boolean
- `url`: string

### Error Property Expectations
The `error` property should be populated based on status:
- **null** when status is: UNINITIALIZED, UNVERIFIED, SESSION_ID_PROVIDED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT, LOGGED_IN, LOGIN_CANCELLED, EXPIRED
- **Error instance** when status is: ERROR

**Note**: `LOGIN_CANCELLED` and `EXPIRED` are *outcomes*, not faults. The status by itself
already tells the app everything it needs to know, so no error object comes along with them.
Save `error` for `ERROR`, where the status alone doesn't explain what went wrong.

#### What `error` holds
A `NewgroundsIO.models.objects.Error` **model instance**, never a bare string or an object
literal built on the spot. It's whatever `Error` the failure produced: either the one that came
back on the server response, or one from
[`NewgroundsIO.Errors.getError()`](NewgroundsIO.Errors) when the client raises the fault itself.
Its readable fields:
- `code`: integer, one of the [`NewgroundsIO.Errors`](NewgroundsIO.Errors) constants
- `message`: string, a human-readable explanation

### Thread Safety
This object is typically returned as a snapshot of session state at a specific moment. It should be treated as **read-only** by consuming code to avoid race conditions with the internal session management.

---

## Status Lifecycle

### Typical Flow
1. **UNINITIALIZED**: Session not yet created
2. **UNVERIFIED**: Session created with ID, awaiting server validation
3. **NOT_LOGGED_IN**: Server validated session, but no user login
4. **WAITING_FOR_PASSPORT**: Login window opened, awaiting user action
5. **LOGGED_IN**: User successfully authenticated

### Embedded Flow (app hosted on Newgrounds.com)
1. **SESSION_ID_PROVIDED**: Session ID arrived in the URL, not yet validated
2. **LOGGED_IN**: Server validated the supplied ID and attached the user

The login prompt gets skipped entirely here, since the host already authenticated the player.

### Alternative Outcomes
- **LOGIN_CANCELLED** - User explicitly clicked a button/link to cancel the login process
- **EXPIRED** - Server reports session ID is no longer valid
- **ERROR** - Network failure, invalid response, or other error condition

### Transitional vs Terminal States
- **Transitional** (may change): UNINITIALIZED, UNVERIFIED, SESSION_ID_PROVIDED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT
- **Terminal** (typically final): LOGGED_IN, LOGIN_CANCELLED, EXPIRED, ERROR

**Note**: `LOGIN_CANCELLED` and `EXPIRED` are terminal for the *session that produced them*, not
for the app. Both leave the session dead on the server, so a correct implementation throws it
away. The next `checkSession()` then starts a fresh one and the flow picks up from the top.
These are only dead ends if you hang onto the rejected session id and keep retrying it.
