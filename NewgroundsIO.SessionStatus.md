# SessionStatus

## Namespace:
`NewgroundsIO`

## Overview

The **SessionStatus** object is a model used to represent the current state of a client session. This does NOT model an actual session, merely the results of an `NGIO.checkSession()` call.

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
- `NGIO.checkSession()` - Calls `AppState.getSessionStatus()` internally and returns the result to the caller

### Relationship to Session Model
This object represents the **result of checking** a session's status, not the session itself. The actual session data is managed separately in `NGIO.appState.session` as a `NewgroundsIO.models.objects.Session` instance.

---

## Property Usage Guidelines

### Status Constants
The `status` property should always be set to one of the defined constants:
- **UNINITIALIZED** - Initial state, no session exists yet
- **UNVERIFIED** - Session exists but not yet validated with server
- **NOT_LOGGED_IN** - Session validated but no user attached (guest session)
- **WAITING_FOR_PASSPORT** - Transitional state during login flow
- **LOGGED_IN** - Session validated with user attached (normal state)
- **LOGIN_CANCELLED** - Terminal state, user cancelled login
- **EXPIRED** - Terminal state, session no longer valid on server
- **ERROR** - Terminal state, something went wrong

### User Property Expectations
The `user` property should be populated based on status:
- **null** when status is: UNINITIALIZED, UNVERIFIED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT, LOGIN_CANCELLED, EXPIRED, ERROR
- **User instance** when status is: LOGGED_IN

**Note**: The `user` property is only meaningful when `status` is LOGGED_IN. In all other states, it should be null.

#### User Model Shape
When populated, the User object will have:
```
{
    id: <integer>,
    name: <string>,
    supporter: <boolean>,
    url: <string>
}
```

### Error Property Expectations
The `error` property should be populated based on status:
- **null** when status is: UNINITIALIZED, UNVERIFIED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT, LOGGED_IN
- **Error instance** when status is: LOGIN_CANCELLED, EXPIRED, ERROR (or any failure state)

#### Error Model Shape
When populated, the Error object will have:
```
{
    code: <integer>,
    message: <string>
}
```

### Thread Safety
This object is typically returned as a snapshot of session state at a specific moment. It should be treated as **read-only** by consuming code to avoid race conditions with the internal session management.

---

## Status Lifecycle

### Typical Flow
1. **UNINITIALIZED** → Session not yet created
2. **UNVERIFIED** → Session created with ID, awaiting server validation
3. **NOT_LOGGED_IN** → Server validated session, but no user login
4. **WAITING_FOR_PASSPORT** → Login window opened, awaiting user action
5. **LOGGED_IN** → User successfully authenticated

### Alternative Outcomes
- **LOGIN_CANCELLED** - User explicitly clicked a button/link to cancel the login process
- **EXPIRED** - Server reports session ID is no longer valid
- **ERROR** - Network failure, invalid response, or other error condition

### Transitional vs Terminal States
- **Transitional** (may change): UNINITIALIZED, UNVERIFIED, NOT_LOGGED_IN, WAITING_FOR_PASSPORT
- **Terminal** (typically final): LOGGED_IN, LOGIN_CANCELLED, EXPIRED, ERROR
