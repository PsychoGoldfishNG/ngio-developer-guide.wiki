# NGIO Wrapper Class

## Overview

The **NGIO wrapper** is a singleton-style helper that sits on top of the core NGIO system. It exists to make the API easier to use for games and applications by:

- Managing session state in a safe, centralized way
- Preventing unnecessary server calls
- Provide a simple API for games and apps
- Hide lower-level component and networking complexity
- Providing a consistent, beginner-friendly interface

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals

- **Singleton**: only one NGIO instance should ever exist
- **Simplified Interfaces**: wrap complicated processes and component execution
- **Predictable output**: all callbacks receive predictable data shapes
- **Safe defaults**: missing data never causes crashes
- **Asynchronous Execution**: methods communicating with the API server run callback code after the server responds, without blocking execution.
- **Language-agnostic**: no syntax assumptions

---

## Key Concepts

| Term | Description |
|----|----|
| Core | Low-level object responsible for network requests (see NewgroundsIO.core) |
| Component | A Newgrounds.io server component (e.g. `App.startSession`, `Medal.unlock`, etc) |
| Session | Server-issued object identifying the client |
| User | Optional user object attached to a session |
| Passport | The web interface for attaching a user's login to a client session |
| Model | An object representing a specific item in the Newgrounds.io ecosystem, such as `Newgrounds.io.models.objects.User` |
| Namespace | A path or prefix used for organizing object types and avoiding naming collisions, for example `Newgrounds.io.models.objects` |
| Callback | Function supplied by the caller that is only executed after an action is completed (typically asynchronous) |

Specific **models** will be referred to using their presumed **namespace**, for example:
- `NewgroundsIO.models.objects.User` is an object representing of a Newgrounds user, with `id`, `name`, `url` and `supporter` properties.
- `NewgroundsIO.models.components.App.logEvent` - Is an object representing all the information needed to execute the *App.logEvent* component: `host` and `event_name`.

---

## Constants (set once, never change)

### SESSION_STATUS_UNINITIALIZED
- **Type**: String
- **Value**: uninitialized
- **Description**: Indicates that a session has not been provided or created yet.

### SESSION_STATUS_NOT_LOGGED_IN
- **Type**: String
- **Value**: not-logged-in
- **Description**: Indicates that a session has been created, but is not attached to a user login yet.

### SESSION_STATUS_LOGGED_IN 
- **Type**: String
- **Value**: logged-in
- **Description**: Indicates that a session has been created and attached to a user login.

### SESSION_STATUS_ERROR
- **Type**: String
- **Value**: error
- **Description**: Indicates there has been an error in using or obtaining a session.

### CHECKSESSION_THROTTLE_TIME
- **Type**: Number
- **Value**: 3
- **Description**: The number of seconds to wait between sending App.checkSession or App.startSession requests (used to avoid flooding the server).

---

## Readonly Properties 
These are properties your users can access but not replace.

### core
- **Type**: A `NewgroundsIO.core` instance.
- **Description**: This object handles all of the complex data validation, network communication and observer-style object updates. (Making this public grants access to advanced use cases outside of this wrapper)

### appVersion
- **Type**: String
- **Description**: This value stores the version of the current build, in x.xx.xxx format

---

## Private Properties 
These are properties used internally by this object.

### lastCheckSessionTime
- **Type**: Date or Timestamp
- **Default Value**: null
- **Description**: Used to store the last time an App.checkSession or App.startSession request happened.

### passportIsOpen
- **Type**: Boolean
- **Default value**: false
- **Description**: Gets set to true when this object is used to open a Newgrounds Passport/Login window.

---

## Public API (methods your users can access)

### init(appId, encryptionKey, appVersion, useDebugMode)

#### Purpose: 
Initializes this object so it can actually be used.  All other public methods require this to have been called first. Can only be called once!

#### Parameters: 
  **appId**
  - **Type**: String
  - **Description**: This is the App ID provided by Newgrounds, used to identify a specific game or app.
  - **Required**

  **encryptionKey**
  - **Type**: String
  - **Description**: This is the encoded encryption key provided by Newgrounds, used for obfuscating specific components to help prevent cheating.
  - **Required**

  **appVersion**
  - **Type**: String
  - **Description**: This is used to store the version number of this specific build in XX.XXX.XXX style formatting.  This can be compared to a version number saved on the server to notify users when a new version is available.
  - **Default Value**: Null

  **useDebugMode**
  - **Type**: Boolean
  - **Description**: Set this to true if you want to enable debug mode. This will prevent API calls from actually saving to the server, and will include additional information when handling network input and output.  For example, calling the Medal.unlock component will return the expected server response, but the medal won't actually be unlocked to your account.  The core object may log additional information to debug consoles as well.
  - **Default Value**: False

#### Behavior 
  - Check if a core has already been created, and if so, throw an error.
  - Use the `appId`, `encryptionKey` and `useDebugMode` parameters to set a new `NewgroundsIO.core` object to our read-only core property
  - Set the `appVersion` property to the value of the `appVersion` parameter.
  - Create a new `NewgroundsIO.models.components.App.logView` component and execute it using the core to automatically log a new view of this app.

---

### hasSession()

#### Purpose: 
Checks to see if we have a valid session object.

#### Returns: 
Boolean - true if session is valid.

#### Required:
NGIO.init() must have been previously called.

#### Behavior: 
- Check if we have a core instance. If not throw an error.
- Check if core has a `session` value and the session object has an `id` value.  If so, return true.
- Otherwise, return false.

---

### hasUser()

#### Purpose: 
Checks to see if we have a user associated with a session.

#### Returns: 
Boolean - true if we have a user.

#### Required:
NGIO.init() must have been previously called.

#### Behavior:
- Check if we have a valid session using hasSession(). If not, return false.
- Check if core.session.user is set and core.session.user.id is greater than zero.  If so, return true.
- Otherwise return false.

---

### openPassport(target)

#### Purpose: 
Opens the URL for players to log in and attach their user to an existing session. Also notes that a Passport window is open, which will help inform future session checks that we are likely waiting for the user to finish logging in.

#### Parameters: 
  **target**
  - **Type**: String
  - **Default Value**: _blank
  - **Description**: An optional browser target window

#### Returns: 
Boolean - true if the URL was opened.

#### Required:
NGIO.init() must have been previously called.

#### Behavior:
- Check if we have a valid session using hasSession(). If not, return false.
- Check if `passportIsOpen` is true.  If so, return false.
- Check if core.session has a `passport_url` value.  If not return false.
- Otherwise, open the `passport_url` in a new browser window and set `passportIsOpen` to true.

---

### checkSession(callback)

#### Purpose: 
Provides a simplified wrapper for checking the current status of a client session. Result is sent to a user-provided callback.

#### Returns: 
Nothing. Will trigger the provided callback one time instead.

#### Required:
NGIO.init() must have been previously called.

#### Behavior: 
- Create a `sessionStatus` object with the following properties:
  - **status**
    - **Type**: String
    - **Default Value**: NGIO.SESSION_STATUS_UNINITIALIZED
    - **Description**: One of our constant SESSION_STATUS_XXXX codes, indicating the current session state.
  - **user**
    - **Type**: A NewgroundsIO.models.objects.User object, or null
    - **Default Value**: null
    - **Description**: The user associated with the client session, or null if none have logged in yet.
  - **error**
    - **Type**: A NewgroundsIO.models.objects.Error object, or null
    - **Default Value**: null
    - **Description**: If there was a problem with this session, this will contain the error details.

- Determine if we have a complete session and user already using `hasUser()`.
- If we have a complete session with an attached user:
  - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_LOGGED_IN.
  - Set the `user` value of **sessionStatus** to the user object attached to the active session.
  - Trigger the callback with the **sessionStatus** object and exit the function.

- Determine if we have a valid session object using `hasSession()`.  
- If there is no valid session:
  - Create a new `NewgroundsIO.models.components.App.startSession` component.
  - Use the core to execute the component, and when it has completed:
    - Set **lastCheckSessionTime** to the current date/timestamp
    - Check the **success** value in the result object:
      - If success was true:
        - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_NOT_LOGGED_IN.
      - Or, if the result object has an `error` value:
        - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_ERROR.
        - Set the `error` value of **sessionStatus** to the `error` value of the result object.
      - Otherwise:
        - Create a new `NewgroundsIO.models.objects.Error` object and set it's `message` property to *"Either the server is unavailable, or something went wrong with the request"*
        - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_ERROR.
        - Set the `error` value of **sessionStatus** to the new Error object.
    - Trigger the callback with the **sessionStatus** object and exit the function.

- Check the value of **passportIsOpen**.
  - If the value is true:
    - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_WAITING_FOR_USER.
    - Trigger the callback with the **sessionStatus** object and exit the function.

- Check the current date/timestamp against **lastCheckSessionTime**.  
  - If **lastCheckSessionTime** is set, and the difference between it and the current time is less than CHECKSESSION_THROTTLE_TIME:
    - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_NOT_LOGGED_IN. 
    - Trigger the callback with the **sessionStatus** object and exit the function.

- Create a new `NewgroundsIO.models.components.App.checkSession` component.
- Use the core to execute the component, and when it has completed:
  - Set **lastCheckSessionTime** to the current date/timestamp
  - Check the **success** value in the result object:
    - If success was true:
       - Check the core's `session` value for a `user` object.
       - If there is a `user` value:
         - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_LOGGED_IN.
         - Set the `user` value of **sessionStatus** to the user object from the session.
       - Otherwise:
         - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_NOT_LOGGED_IN.
    - Or, if the result object has an `error` value:
      - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_ERROR.
      - Set the `error` value of **sessionStatus** to the `error` value of the result object.
    - Otherwise:
      - Create a new `NewgroundsIO.models.objects.Error` object and set it's `message` property to *"Either the server is unavailable, or something went wrong with the request"*
      - Set the `status` value of **sessionStatus** to NGIO.SESSION_STATUS_ERROR.
      - Set the `error` value of **sessionStatus** to the new Error object.
  - Trigger the callback with the **sessionStatus** object and exit the function.