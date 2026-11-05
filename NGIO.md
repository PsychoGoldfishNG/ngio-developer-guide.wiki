# NGIO Wrapper Class

## Overview

The **NGIO** wrapper is a static helper that sits on top of the core NGIO system. It exists to make the API easier to use for games and applications by:

- Managing session state in a safe, centralized way
- Preventing unnecessary server calls
- Providing a simple API for games and apps
- Hiding lower-level component and networking complexity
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

- **Static**: All properties and methods are exposed at the class level
- **Simplified Interfaces**: Wrap complicated processes and component execution
- **Predictable Output**: All callbacks receive predictable data shapes
- **Safe Defaults**: Missing data never causes crashes
- **Asynchronous Execution**: Methods communicating with the API server run callback code after the server responds, without blocking execution

---

## Where it sits

`NGIO` is the top-level wrapper, and the surface a game is expected to use. It holds a single
[Core](NewgroundsIO.Core) and forwards everything to it: session flow through
[AppState](NewgroundsIO.AppState) and [SessionStatus](NewgroundsIO.SessionStatus), data loads
through `Core` plus `AppState`, and component calls through `Core`'s queue. It adds no wire logic
of its own. It just packages up what the classes below it already do.

Build order: step 9, last. See
[Home: Recommended Build Order](Home#recommended-build-order). It's the only class that touches
all of the others, so there's nothing to gain from writing it any earlier.

---

## Constants
These are set once and never change.

### CHECKSESSION_THROTTLE_TIME
- **Description**: The number of seconds to wait between sending App.checkSession or App.startSession requests (used to avoid flooding the server).
- **Type**: Integer
- **Value**: 3

### KEEP_ALIVE_TIME
- **Description**: The keepAlive function will run once every 300 seconds (5 minutes) to ensure any active sessions do not expire.
- **Type**: Integer
- **Value**: 300

### MEDAL_UNLOCK_RETRY_TIME
- **Description**: The `retryPendingMedalUnlocks()` function will run once every 30 seconds to re-send medal unlocks that were never confirmed.
- **Type**: Integer
- **Value**: 30

---

## Read-Only Static Properties
These are properties other scripts can access but not replace.

### `core`
- **Description**: This object handles all of the complex data validation, network communication and observer-style object updates. (Making this public grants access to advanced use cases outside of this wrapper)
- **Type**: A `NewgroundsIO.Core` instance.
- **Notes**: The wrapper methods below drive this instance for you, and that's how `core` is meant to be used. It's exposed only for the cases this wrapper doesn't cover. Its full method surface is specified in [NewgroundsIO.Core](NewgroundsIO.Core).

---

## Public Static Properties
These are properties other scripts can read and set.

### `keepGuestMedalUnlocks`
- **Description**: Whether a medal unlock attempted while nobody is signed in is kept and sent once a player signs in.
- **Type**: Boolean
- **Default Value**: true
- **Notes**:
  - Setting it stores the value and, if `core` is set, copies it to `core.medalUnlockQueue.keepGuestUnlocks`. `init()` copies it to the new queue too, so it works whether it's set before or after `init()`.
  - Leave it true for the usual case: a player earns a medal before signing in, signs in, and gets it. Set it to false when a medal earned signed out must never be awarded later, for example when the game hands out its own reward to signed-out players instead. See [MedalUnlockQueue: Whose unlock is it](NewgroundsIO.MedalUnlockQueue#whose-unlock-is-it).

### `holdGuestMedalUnlocks`
- **Description**: Whether medals unlocked while nobody is signed in wait for the game to claim or discard them, instead of going to whoever signs in next.
- **Type**: Boolean
- **Default Value**: false
- **Notes**:
  - Setting it stores the value and, if `core` is set, copies it to `core.medalUnlockQueue.holdGuestUnlocks`. `init()` copies it to the new queue too, so it works whether it's set before or after `init()`.
  - Turn it on when you want to ask the player whether medals earned signed out are theirs, which matters on machines many people share. Use [`getGuestMedalUnlocks()`](#getguestmedalunlocks), then [`claimGuestMedalUnlocks()`](#claimguestmedalunlocksids-callback-thisarg) or [`discardGuestMedalUnlocks()`](#discardguestmedalunlocksids) with their answer.

### `offerGuestSaves`
- **Description**: Whether a save made while nobody is signed in becomes the local copy of whoever signs in next.
- **Type**: Boolean
- **Default Value**: true
- **Notes**:
  - Setting it stores the value and, if `core` is set, copies it to `core.appState.offerGuestSaves`. `init()` copies it to the new AppState too, so it works whether it's set before or after `init()`.
  - Leave it true for the usual case: a player makes progress before signing in, signs in, and keeps it. Set it to false to keep guest saves away from signed-in players, for example on machines many people share. See [AppState: Whose local copy it is](NewgroundsIO.AppState#whose-local-copy-it-is).
  - If your language has no static getters and setters, a setter method, or applying the value in `init()` only, is fine. Say which in your docs.

### `saveSlotCount`
- **Description**: How many save slots this game has. Every game gets 3, and a game using the supporter expansion gets 10.
- **Type**: Integer
- **Default Value**: 3
- **Notes**:
  - Setting it stores the value and, if `core` is set, copies it to `core.appState.saveSlotCount`. `init()` copies it to the new AppState too, so it works whether it's set before or after `init()`.
  - It's only used when the slot list can't be loaded: nobody is signed in, or the gateway can't be reached. That many slots are still listed, so the player has somewhere to save. A slot list from the gateway always takes over once it loads. See [AppState: mergeWithoutCloudList()](NewgroundsIO.AppState#mergewithoutcloudlist).
  - Set it to 10 only if the game has the supporter expansion turned on.

---

## Private Static Properties
These are properties only used internally by this object.

### `lastCheckSessionTime`
- **Description**: Used to store the last time an App.checkSession or App.startSession request happened.
- **Type**: Date or Timestamp
- **Default Value**: null
- **Notes**: `endSession()` sets this back to null, so the next `checkSession()` can start a fresh session right away.

### `sessionStartPending`
- **Description**: True while an App.startSession request is out and hasn't been answered yet.
- **Type**: Boolean
- **Default Value**: false
- **Notes**: While this is true, `checkSession()` answers from local state instead of contacting the server. See [checkSession](#checksessioncallback-thisarg) for why.

### `lastKeepAliveTime`
- **Description**: The timestamp of the last `keepAlive()` ping. Used only to space pings apart when nothing else does.
- **Type**: Date or Timestamp
- **Default Value**: null
- **Optional Property**
- **Notes**: Needed only when [`startKeepAliveTimer()`](#startkeepalivetimer) is **not** implemented.
  - With a timer: `startKeepAliveTimer()` registers `keepAlive()` with a repeating timer or interval that fires it every `KEEP_ALIVE_TIME` seconds on its own. The pings are already spaced correctly, so there's nothing to remember and this field goes unused. Leave it out.
  - Without one: on a platform that has no independent timer facility, like some older Unity versions or any runtime that only gives you a per-frame update hook, `keepAlive()` has to be pumped from the game's main loop, which calls it every frame. This field then becomes the throttle. `keepAlive()` compares the current time against it and returns early until `KEEP_ALIVE_TIME` seconds have gone by, updating it only when it actually pings. See [`keepAlive()`](#keepalive).

---

## Public Static API
These methods are organized into logical groups that follow a typical development workflow. Start with initialization and session management, then load app configuration and game content as needed.

---

### Reading a component's outcome: the three failure layers

Every asynchronous method below hands its callback an `error` that's null on success. **That error
has to be assembled from three separate layers**, and checking one of them while assuming it covers
the others is the easiest mistake to make here. It always fails the same way, too: a failed call
gets reported as a successful empty one.

| Layer | What it looks like | What it means |
|---|---|---|
| **Transport** | no response object at all | Nothing reached the gateway, or nothing came back |
| **Envelope** | `response.success` is not true | The request as a whole was rejected. No component ran |
| **Component** | `result.success` is not true | *This* component failed; siblings in the same request may have succeeded |

The component layer exists because one request can carry several components, which makes "did it
work?" a question **per component**. It's also the ordinary shape of *"you are not logged in"*: a
session-gated component gets refused individually, inside a perfectly successful envelope.

Unless a method says otherwise, here's how each one resolves its `error`:

- If there's no response, **or** `response.success` is not true, use `response.error` if it has
  one, and otherwise a newly created error. **Never leave `error` null on this branch.**
- Otherwise take `response.getResult()`:
  - If it's null, use an `INVALID_RESPONSE` error.
  - If `result.success` is not true, use `result.error` if it has one, and otherwise a newly
    created error.

Two details here are easy to get wrong, and both produce a silent failure rather than a visible one:

- **Test `result.success`, not `result.error`.** A refused component isn't obliged to carry an
  error object, so testing only `error` lets that case through as a success.
- **A null response is not a success.** Returning `(null, null)`, with no value and no reason,
  tells the caller the gateway answered with nothing, when in fact nothing answered at all. It
  looks exactly like a component that legitimately returned nothing.

**Any time `error` is not null, the value handed back alongside it has to be null.** Returning both
just invites callers to use a value the server never confirmed.

---

## Core Initialization & Session Management
**Purpose**: Essential methods for starting your app and managing user authentication. These are typically called first and used throughout your app's lifecycle.

**When to use**: At app startup (init), during login flows (checkSession, openPassport), and when managing user state.

---

### init(`appId`, `encryptionKey`, `buildVersion`, `useDebugMode`)
**Asynchronous**: No

#### Purpose: 
Initializes the global **Core** object and starts the keep-alive timer (if timers are supported).

#### Parameters: 
`appId`
- **Description**: This is the App ID provided by Newgrounds, used to identify a specific game or app.
- **Type**: String
- **Required**

`encryptionKey`
- **Description**: This is the encoded encryption key provided by Newgrounds, used for obfuscating specific components to help prevent cheating.
- **Type**: String
- **Required**

`buildVersion`
- **Description**: This is used to store the version number of this specific build in XX.XXX.XXX style formatting.  This can be compared to a version number saved on the server to notify users when a new version is available.
- **Type**: String
- **Optional**
- **Default Value**: null
- **Notes**: Accept this parameter regardless. Whether a value gets supplied is up to the developer using the library, and the only thing that consumes it is the `App.getCurrentVersion` and `clientDeprecated` update-check system. They should leave it null unless they've set a version in their Newgrounds project's "Version Control" settings. Otherwise `App.getCurrentVersion` can come back flagging the client as deprecated when there was nothing to compare it against.

`useDebugMode`
- **Description**: Set this to true if you want to enable debug mode. This will prevent API calls from actually saving to the server, and will include additional information when handling network input and output.  For example, calling the Medal.unlock component will return the expected server response, but the medal won't actually be unlocked to your account.  The **Core** object may also log additional information to debug consoles if this is true.
- **Type**: Boolean
- **Optional**
- **Default Value**: false

#### Returns:
Nothing.

#### Behavior: 
- Check if `core` has already been set. If it has, **log a warning and return**. Don't throw.

- Create a new `NewgroundsIO.Core` instance (using the provided `appId`, `encryptionKey`, `buildVersion`, and `useDebugMode` parameters) and set it to the `core` property.
- Set `core.medalUnlockQueue.keepGuestUnlocks` to `keepGuestMedalUnlocks`.
- Set `core.medalUnlockQueue.holdGuestUnlocks` to `holdGuestMedalUnlocks`.
- Set `core.appState.offerGuestSaves` to `offerGuestSaves`.
- Set `core.appState.saveSlotCount` to `saveSlotCount`.
- Build an `App.logView` component through the object factory.
- Set its `host` property to `core.appState.host`, or `"N/A"` if that is empty.
- Call `core.executeComponent(component, null)` to automatically log a new view event.
- Call `startKeepAliveTimer()` if it has been implemented.
- Call `startMedalUnlockRetryTimer()` if it has been implemented.

#### Notes:
- **Re-initializing does nothing, and isn't an error.** Throwing would make `init()` unsafe to call defensively, and drop-in UI components count on being able to call it without knowing whether the host app already did. Warn, so the redundant call shows up in a debug console, then carry on with the existing `core`.
- **`host` has to be set on the logView component.** It's what tells the server which domain the view came from, and host-approval checks depend on it. Sending the view without it isn't an error the server reports back. The data is just wrong.

---

### hasSession()
**Asynchronous**: No

#### Purpose: 
Checks to see if we have a valid session object.

#### Returns: 
`hasSession`
- **Description**: True if we have a session with an id value, and it's not expired.
- **Type**: Boolean

#### Behavior: 
- If `core` is not set, throw an error.

- If `core.appState.session` isn't set, `core.appState.session.id` is empty, or `core.appState.session.expired` is true:
  - Return false.

- Otherwise, return true.

---

### hasUser()
**Asynchronous**: No

#### Purpose: 
Checks to see if we have a user associated with a session.

#### Returns: 
`hasUser`
- **Description**: True if we have a session with an attached user model.
- **Type**: Boolean

#### Behavior:
- If `core` is not set, throw an error.

- If `hasSession()` is false:
  - Return false.

- If `core.appState.session.user` is not set, return false.
- Otherwise, return true.

---

### getUser()
**Asynchronous**: No

#### Purpose: 
Gets the User object associated with the client session, or null if no user is attached.

#### Returns:
`user`
- **Description**: The **User** model attached to the session, or null if no user or session exist yet.
- **Type**: A `NewgroundsIO.models.objects.User` object or null.

#### Behavior:
- If `core` is not set, throw an error.

- If `hasUser()` is true:
  - Return `core.appState.session.user`.
- Otherwise:
  - Return null.

---

### openPassport(`target`)
**Asynchronous**: No

#### Purpose: 
Opens the URL for players to log in and attach their user to an existing session. Also notes that a Passport window is open, which will help inform future session checks that we are likely waiting for the user to finish logging in.

#### Parameters: 
`target`
- **Description**: An optional browser target window
- **Type**: String
- **Optional**
- **Default Value**: _blank

#### Returns: 
`passportIsOpen`
- **Description**: True if the passport URL was opened.
- **Type**: Boolean

#### Notes:
In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup.

#### Behavior:
- If `core` is not set, throw an error.

- If `hasSession()` is false (we can't log in yet), or `hasUser()` is true (we already have logged in):
  - Return false.

- If `core.appState.passportIsOpen` is true (we've already opened Passport):
  - Return false.

- If `core.appState.session.passport_url` is empty (we likely need to load the session state still):
  - Return false.

- Use a platform-specific method to open `core.appState.session.passport_url` in a new browser window with `target` as the window name.
- If your platform can tell that the window didn't open (in a browser, `window.open()` returns null when a popup blocker stops it), return false here, **without** setting `passportIsOpen`.
- Set `core.appState.passportIsOpen` to true.
- Return true.

> **Don't mark Passport as open when it never opened.** `passportIsOpen` stops `openPassport()`
> from opening a second window, and makes `getSessionStatus()` report that it's waiting for the
> player to log in. Set it for a blocked window and the player can't try again: every later call
> is refused, and the game waits for a login that can't happen. Some platforms can't tell whether
> a window opened. On those, treat it as opened.

---

### keepAlive()
**Asynchronous**: No

#### Purpose:
Executes the **Gateway.ping** component if we have an authenticated session with an attached user.

#### Notes:
If `startKeepAliveTimer()` is implemented, this should probably be a private method, as users wouldn't need to call it directly.

#### Returns:
Nothing.

#### Behavior: 
- If `core` is not set, throw an error.

- If `hasUser()` is false, return (we only want to keep authenticated sessions from expiring).

- If `startKeepAliveTimer` is not implemented, make sure this call won't flood the server:
  - compare the current date/timestamp to `lastKeepAliveTime`.
    - if `lastKeepAliveTime` is set and less than KEEP_ALIVE_TIME seconds have elapsed, return.
    - otherwise update `lastKeepAliveTime` to the current date/timestamp.

- Call `sendPing()` to ping the server and keep the session alive.

---

### retryPendingMedalUnlocks(callback, thisArg)
**Asynchronous**: Yes

#### Purpose:
Re-sends any medal unlock that was requested but never confirmed.

#### Parameters:
`callback`
- **Signature**: `callback(outcomes)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in
- **Optional**

#### Returns:
Nothing.

#### Callback Parameters:
`outcomes`
- **Description**: One entry per medal this pass sent, each with a `status` saying whether it unlocked (see [MedalUnlockQueue: Outcome status](NewgroundsIO.MedalUnlockQueue#outcome-status)). An empty list when nothing was waiting.
- **Type**: An array or list
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Call `retryPending(callback, thisArg)` on the core's medal unlock queue.

#### Notes:
- That one call is the whole method. All of the behavior lives in
  [MedalUnlockQueue](NewgroundsIO.MedalUnlockQueue), which decides what is still pending, what is
  already in flight, and what the gateway has ruled on. This class owns the cadence and nothing
  else.
- This mirrors [`keepAlive()`](#keepalive) exactly, including how it is driven.
  [`startMedalUnlockRetryTimer()`](#startmedalunlockretrytimer) runs it on a timer where the
  platform has one, and where it does not, developers can call this from their main loop the same
  way they call `keepAlive()`. It is also safe to call by hand, for instance on an
  application-level "back online" event.
- The timer passes no arguments, so its passes have no callback. To hear about those, use
  [`addMedalRetryListener()`](#addmedalretrylistenerlistener-thisarg).

---

### addMedalRetryListener(listener, thisArg)
**Asynchronous**: No

#### Purpose:
Calls `listener(outcomes)` after every retry pass that sent anything, including the ones the
retry timer runs.

#### Parameters:
`listener`
- **Signature**: `listener(outcomes)`, with the same `outcomes` as `retryPendingMedalUnlocks()`'s callback
- **Type**: Function
- **Required**

`thisArg`
- **Description**: Context to invoke `listener` in
- **Optional**

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.
- Call `addRetryListener(listener, thisArg)` on the core's medal unlock queue.

#### Notes:
- This is how a game hears that a medal earned while the connection was down has now unlocked.
  Look for outcomes whose `status` is `UNLOCKED`, and refresh whatever shows the player's medals.
- Adding the same listener with the same `thisArg` twice has no further effect.

---

### removeMedalRetryListener(listener, thisArg)
**Asynchronous**: No

#### Purpose:
Stops a listener added with `addMedalRetryListener()`.

#### Parameters:
`listener`
- **Description**: The listener to remove
- **Type**: Function
- **Required**

`thisArg`
- **Description**: The `thisArg` it was added with
- **Optional**

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.
- Call `removeRetryListener(listener, thisArg)` on the core's medal unlock queue.

---

### getGuestMedalUnlocks()
**Asynchronous**: No

#### Purpose:
Lists the ids of medals unlocked while nobody was signed in, still waiting to be sent or discarded.

#### Returns:
An array or list of medal ids. Empty when there are none.

#### Behavior:
- If `core` is not set, throw an error.
- Return `getGuestIds()` from the core's medal unlock queue.

#### Notes:
- Only useful with [`holdGuestMedalUnlocks`](#holdguestmedalunlocks) on. Otherwise these go to the next player who signs in on their own.

---

### claimGuestMedalUnlocks(ids, callback, thisArg)
**Asynchronous**: Yes

#### Purpose:
Sends guest medal unlocks for the signed-in player.

#### Parameters:
`ids`
- **Description**: The medal ids to claim.
- **Type**: An array or list of numbers
- **Required**

`callback`
- **Signature**: `callback(outcomes)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in
- **Optional**

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.
- Call `claimGuestUnlocks(ids, callback, thisArg)` on the core's medal unlock queue.

#### Notes:
- A claimed medal that can't be sent yet is kept as the player's own and retried. With nobody signed in, nothing is claimed and the callback gets an empty list. See [MedalUnlockQueue](NewgroundsIO.MedalUnlockQueue#claimguestunlocksids-callback-thisarg).

---

### discardGuestMedalUnlocks(ids)
**Asynchronous**: No

#### Purpose:
Drops guest medal unlocks without sending them.

#### Parameters:
`ids`
- **Description**: The medal ids to drop.
- **Type**: An array or list of numbers
- **Required**

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.
- Call `discardGuestUnlocks(ids)` on the core's medal unlock queue.

---

### checkSession(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose: 
Provides a simplified wrapper for checking the current status of a client session. Result is sent to a user-provided callback. Updates to sessions will be automatically reflected in the core's `session` object

#### Parameters: 
`callback`
- **Signature**: `callback(sessionStatus)`
- **Type**: Function
- **Required**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns: 
Nothing.

#### Callback Parameters:
`sessionStatus`:
- **Description**: An up-to-date object representing the status of the current client session.
- **Type**: `NewgroundsIO.SessionStatus`
- **Required**

#### Behavior: 
- If `core` is not set, throw an error.

- First create a new `sessionStatus` object that will contain all of our session status information. Populate it with the following values:
  - `status`
    - **Type**: String
    - **Value**: `NewgroundsIO.SessionStatus.UNINITIALIZED`
    - **Description**: One of our constant `NewgroundsIO.SessionStatus.XXXX` codes, indicating the current session state.
  - `user`
    - **Type**: A NewgroundsIO.models.objects.User object, or null
    - **Value**: null
    - **Description**: The user associated with the client session, or null if none have logged in yet.
  - `error`
    - **Type**: A NewgroundsIO.models.objects.Error object, or null
    - **Value**: null
    - **Description**: If there was a problem with this session, this will contain the error details.

- Determine if we have a complete session and user already using `hasUser()`.
- If we have a complete session with an attached user, we can assume the user is logged in and their session is valid. Do the following:
  - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.LOGGED_IN`.
  - Set the `user` value of **sessionStatus** to the user object attached to the active session.
  - Trigger the callback with the **sessionStatus** object and exit the function.

- If **sessionStartPending** is true, or **lastCheckSessionTime** is set and the difference between it and the current time is less than CHECKSESSION_THROTTLE_TIME:
  - Perform the **Report the status from local state** procedure described below, then exit the function.

> **Only one session start can be out at a time.** If two `App.startSession` requests are out at
> once, the server creates two sessions, and whichever answer arrives last replaces the other. If
> the game already opened Passport on the first one, the player signs in on a session the app no
> longer holds, and the login is never seen.
>
> The throttle on its own can't prevent this. A start that takes longer than
> `CHECKSESSION_THROTTLE_TIME` to come back lets the game's next poll through, and that poll would
> send a second start. That's why **sessionStartPending** is checked here too, regardless of the
> throttle.

> **The `passportIsOpen` check belongs *inside* the local-answer branch.** It's tempting to test
> `passportIsOpen` first and return early any time it's true, since the user is obviously still
> logging in. **That deadlocks the login flow.**
>
> `passportIsOpen` is only ever cleared by a *server response* (see
> [AppState](NewgroundsIO.AppState) `setValueFromResult()`). So if `checkSession()` returns before
> contacting the server whenever that flag is set, the flag can never get cleared, the login can
> never be observed as complete, and the app polls forever.
>
> Checking it only inside the local-answer branch keeps both behaviors. Rapid repeat calls get
> answered locally with `WAITING_FOR_PASSPORT`, while calls that clear the throttle still reach
> the server and can see the login finish.

- Set **lastCheckSessionTime** to the current date/timestamp. The throttle limits how often the server gets polled, so a game that calls this every frame doesn't flood it.

- Determine if we have a valid session object using `hasSession()`.  
- If there is no valid session, we'll need to obtain a new one from the server. Perform the
  **Start a new session** procedure described below, then exit the function.

- If we get to this point, we have a valid session with no attached user.  We will need to check the server to see if that has changed by doing the following:
  - Create a new `NewgroundsIO.models.components.App.checkSession` component.
  - Remember the current value of `core.appState.session.id`. This is the session the check is about.
  - Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that will execute when the component has completed:
    - If `core.appState.session.id` no longer matches the id you remembered, the session was cleared or replaced while the check was in flight. Perform the **Report the status from local state** procedure below, then exit the function. Don't act on the response at all.
    - If the response itself failed (no response, or its `success` is not true):
      - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.ERROR`.
      - Set the `error` value of **sessionStatus** to the response's error if it has one, otherwise to a newly created error.
    - Otherwise check the **success** value in the result object:
      - If success was true:
         - Check `core.appState.session` for a `user` object.
         - If there is a `user` value, we know the user finished logging in and can do the following:
           - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.LOGGED_IN`.
           - Set the `user` value of **sessionStatus** to the user object from the session.
         - Otherwise, if `core.appState.passportIsOpen` is true, the login window is still open:
           - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.WAITING_FOR_PASSPORT`.
         - Otherwise, we know the user is not logged in and can do the following:
           - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.NOT_LOGGED_IN`.
      - Otherwise, if the result has an `error` object, check its `code` value:
        - If the code is `NewgroundsIO.Errors.EXPIRED_SESSION`, the server has rejected this session id. **Do not report this as an error.** Instead:
          - Call `core.appState.invalidateSession()` to discard the dead session.
          - Perform the **Start a new session** procedure below, then exit the function.
        - If the code is `NewgroundsIO.Errors.CANCELLED_SESSION`, the user cancelled the login on the server:
          - Call `core.appState.invalidateSession()` to discard the dead session.
          - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.LOGIN_CANCELLED`.
        - Otherwise we can just pass the response error by doing the following:
          - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.ERROR`.
          - Set the `error` value of **sessionStatus** to the `error` value of the result object.
      - Otherwise, if there is no error object to pass along, we'll need to make one:
        - Create a new `NewgroundsIO.models.objects.Error` object and set its `message` property to *"Either the server is unavailable, or something went wrong with the request"*
        - Set the `error` value of **sessionStatus** to the new Error object.
    - Finally, trigger the callback with the **sessionStatus** object and exit the function.

> **A check can come back for a session the app no longer holds.** The game polls while Passport
> is open, the player gives up and signs out, and the game asks for a fresh session. The poll that
> went out before the sign-out can still be answered after the new session has started.
>
> [AppState](NewgroundsIO.AppState) already refuses to cache that answer (see
> `isStaleSessionResult()`), but this callback has to ignore it too. If the old session's answer is
> an `EXPIRED_SESSION` error, the branch above would call `invalidateSession()` and throw away the
> **new** session, then start yet another one.

#### Sub-procedure: Report the status from local state

Three paths above use this: the throttle, a session start that's still out, and a check whose
session went away while it was in flight. All three answer without contacting the server, and all
three have to report the same way.

- Check the value of `core.appState.passportIsOpen`:
  - If it is true, the user is focused on the login page. Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.WAITING_FOR_PASSPORT`.
- Otherwise, check if `core.appState.session.verified` is false:
  - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.UNVERIFIED`. (We have a session but haven't received server verification yet, or a session start is still out)
- Otherwise:
  - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.NOT_LOGGED_IN`. (We have a verified session but no user)
- Trigger the callback with the **sessionStatus** object.

#### Sub-procedure: Start a new session

Two paths above use this: the one where no valid session exists, and the one where the server
rejects the session we already have. Both have to report identical statuses for identical server
responses, so implement it once and call it from both.

- Create a new `NewgroundsIO.models.components.App.startSession` component.
- Set **sessionStartPending** to true.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that will execute when the component has completed:
  - Set **sessionStartPending** to false. Do this first, on every path, including a failed or missing response. A flag that stays set makes every later `checkSession()` answer locally, forever.
  - If the response itself failed (no response, or its `success` is not true):
    - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.ERROR`.
    - Set the `error` value of **sessionStatus** to the response's error if it has one, otherwise to a newly created error.
  - Otherwise check the **success** value in the result object:
    - If success was true:
      - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.NOT_LOGGED_IN`.
    - Or, if the result object has an `error` value:
      - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.ERROR`.
      - Set the `error` value of **sessionStatus** to the `error` value of the result object.
    - Otherwise:
      - Create a new `NewgroundsIO.models.objects.Error` object and set its `message` property to *"Either the server is unavailable, or something went wrong with the request"*
      - Set the `status` value of **sessionStatus** to `NewgroundsIO.SessionStatus.ERROR`.
      - Set the `error` value of **sessionStatus** to the new Error object.
  - Trigger the callback with the **sessionStatus** object.

> This sub-procedure deliberately bypasses the **lastCheckSessionTime** throttle. It only ever
> runs as a single follow-up to a call that already cleared the throttle, so it can't loop. If
> the `startSession` itself fails, report `ERROR` rather than retrying.

> **A rejected session has to be discarded, not just reported.** The gateway reports a rejected
> session inside a **successful** response. The outer response has `success: true`, and only the
> inner result carries `success: false` with an error code. So the HTTP-level check passes, and
> it's easy to treat error 104 as an ordinary failure.
>
> Error `104` (`EXPIRED_SESSION`) comes back for session ids that are **invalid or expired**.
> That's a lifecycle event, not an error to surface to anyone. The right response is to throw the
> session away and transparently start a new one, so the player just gets treated as a new user.
>
> Discarding means clearing the session id from **memory and from persistent storage**. If the
> saved id survives, the next app launch restores that same dead id and fails in exactly the same
> way, which turns a recoverable condition into a permanent one the player can't get past.
>
> Error `111` (`CANCELLED_SESSION`) leaves the session just as dead on the server, so discard it
> too. The status reported back to the caller still stays `LOGIN_CANCELLED`, so the app can tell
> the user what happened.
>
> More generally: **any result whose error says the session is gone should invalidate local
> session state**, no matter which component returned it.

---

### endSession(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose: 
Logs the client/user out of an existing session.

#### Parameters: 
`callback`
- **Signature**: `callback()`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
None.

#### Behavior: 
- If `core` is not set, throw an error.

- If `hasSession()` is false:
  - If `callback` is provided, call it.
  - Return (there is nothing to end).

- Create a new `NewgroundsIO.models.components.App.endSession` component.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is an internal handler:
  - If `callback` is provided, call it with no parameters (the result is ignored to maintain the no-parameter signature).
- Call `core.appState.clearSession()` immediately to clear the local session, along with everything cached for that player: medal unlocks, save slot data, the medal score, and the Passport-open flag (this happens instantly while the server request is still pending).
- Set **lastCheckSessionTime** to null, so the next `checkSession()` starts a fresh session right away instead of reporting on the one that was just cleared.

> Resetting the throttle here is safe. A check that was still in flight for the old session can't
> overwrite the new one (see [checkSession](#checksessioncallback-thisarg)), and the next call
> re-arms the throttle as usual.

#### What this method does and does not tell you

Three things about the design above are easy to misread. All three are intentional, and all three
are worth documenting for game developers rather than working around:

1. **The callback carries no outcome.** There's no result and no error. It fires whether the server
   accepted the request or the request never left the machine. The only way to tell whether
   anything happened is to inspect the state afterwards.
2. **The local session is cleared synchronously**, not from inside the callback, so it's already
   gone by the time the callback runs. That's what makes the log-out feel instant, and it means a
   failed request still logs the user out locally.
3. **The request does reach the server**, and the server really does invalidate the session id.
   Re-offering an ended id gets error `104` (`EXPIRED_SESSION`), the same as an expired one. Don't
   treat `endSession` as a client-side-only operation.

---

## App Configuration & Metadata
**Purpose**: Methods for checking app version status, host approval, and gateway information. Use these to confirm your app is running the correct version on an approved domain.

**When to use**: After initialization, to verify app status. These are especially useful for checking whether users need to update, or whether the app is running on an unauthorized domain.

---

### loadAppData(`propertyNames`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose: 
Bulk-loads requested metadata for the app. (Wraps AppState.loadData)

**Note**: saveSlots will be empty and medals will not show unlock status if this is called before obtaining a session with an attached user.

#### Parameters:
`propertyNames`
- **Description**: An array or list containing the names of values and objects to load. Names can be:
  - gatewayVersion
  - currentVersion
  - hostApproved
  - medals
  - medalScore
  - saveSlots
  - scoreBoards
- **Type**: Array or List
- **Required**

> These names have to match [AppState](NewgroundsIO.AppState) `dataProperties` **exactly**,
> capitalization included. Note `scoreBoards` with a capital B. `loadData()` validates against
> that list and throws on anything it doesn't recognize, so a lowercase `scoreboards` fails at
> runtime rather than being quietly ignored.
>
> Don't confuse it with the server's *result* property, which really is lowercase. The
> `ScoreBoard.getBoards` result carries `scoreboards`, and AppState copies that into `scoreBoards`.

`callback`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns
Nothing.

#### Callback Parameters:
`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

> **The callback takes `error` only.** One parameter, not two.
>
> The underlying `AppState.loadData()` calls back with `(appState, error)`, and this wrapper
> narrows that to just `(error)`. That's deliberate. Anyone calling `NGIO.loadAppData` already
> reaches app state through the `NGIO.get*` accessors like `getMedals()` and `getScoreBoards()`,
> so handing back the AppState instance would add a second way to read the same values, and invite
> callers to hold onto a reference to it.
>
> If you want the two-parameter form, call `core.appState.loadData()` directly.

#### Behavior: 
- If `core` is not set, throw an error.

- Call `core.appState.loadData(propertyNames, ...)`, and when it completes, invoke this method's `callback` with the `error` value only, using `thisArg` as its context.

---

### getGatewayVersion()
**Asynchronous**: No

#### Purpose:
Gets the cached gateway version, or null if not yet loaded.

#### Parameters:
None.

#### Returns:
`gatewayVersion`:
- **Description**: The current version number (in XX.XXX.XXXX format), or null if not yet loaded.
- **Type**: String or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.gatewayVersion`.

---

### loadGatewayVersion(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads the current version of the Newgrounds.io gateway/endpoint from the server.

#### Parameters:
`callback`
- **Signature**: `callback(gatewayVersion, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`gatewayVersion`:
- **Description**: The current version number (in XX.XXX.XXXX format).
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['gatewayVersion'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.gatewayVersion`, and the `error` value.

---

### getCurrentVersion()
**Asynchronous**: No

#### Purpose:
Gets the cached current version of this app, or null if not yet loaded.

#### Parameters:
None.

#### Returns:
`currentVersion`:
- **Description**: The version number (in XX.XXX.XXXX format), or null if not yet loaded.
- **Type**: String or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.currentVersion`.

---

### loadCurrentVersion(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads the current (production) version of this app as defined on the server.

#### Parameters:
`callback`
- **Signature**: `callback(currentVersion, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`currentVersion`:
- **Description**: The current version number (typically in XX.XXX.XXXX format), as set on the server.
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['currentVersion'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.currentVersion`, and the `error` value.

---

### getClientDeprecated()
**Asynchronous**: No

#### Purpose:
Gets the cached deprecation status.

#### Parameters:
None.

#### Returns:
`clientDeprecated`:
- **Description**: True if the local build version differs from the server's current version.
- **Type**: Boolean
- **Required**
- **Notes**: **Not nullable.** [AppState](NewgroundsIO.AppState) defaults `clientDeprecated` to `false`, and this getter only returns that property, so it has nowhere to introduce a null. Use `hasLoaded('currentVersion')` to tell "not loaded yet" apart from "loaded and false". See the note under [getMedalScore](#getmedalscore) on which of these getters are genuinely nullable.

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.clientDeprecated`.

---

### loadClientDeprecated(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Determines if the local, build version is different from the current production version as defined on the server.

#### Parameters:
`callback`
- **Signature**: `callback(clientDeprecated, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`clientDeprecated`:
- **Description**: True if the local build version differs from the server's current version.
- **Type**: Boolean
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['currentVersion'], ...)` (clientDeprecated is loaded with the same component as currentVersion). When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.clientDeprecated`, and the `error` value.

---

### getHostApproved()
**Asynchronous**: No

#### Purpose:
Gets the cached host approval status.

#### Parameters:
None.

#### Returns:
`hostApproved`:
- **Description**: True if the current hostname is approved to run this app.
- **Type**: Boolean
- **Required**
- **Notes**: **Not nullable.** [AppState](NewgroundsIO.AppState) defaults `hostApproved` to `true`, on the principle of "assume approved until the server says otherwise", and this getter only returns that property. Use `hasLoaded('hostApproved')` to tell "not loaded yet" apart from "loaded and approved". See the note under [getMedalScore](#getmedalscore).

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.hostApproved`.

---

### loadHostApproved(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Determines if the site hosting this app is permitted to do so according to the licensing settings on the server.

#### Parameters:
`callback`
- **Signature**: `callback(hostApproved, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`hostApproved`:
- **Description**: True if the current hostname is approved to run this app.
- **Type**: Boolean
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['hostApproved'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.hostApproved`, and the `error` value.

---

## Game Content - Medals
**Purpose**: Methods for accessing achievement/medal data. Medals are a core feature for tracking player accomplishments.

**When to use**: Load medals at the start of your game or when displaying achievement screens. Use getMedal() to check specific medal status during gameplay.

---

### getMedals()
**Asynchronous**: No

#### Purpose:
Gets this app's cached medals, or null if not yet loaded.

#### Parameters:
None.

#### Returns:
`medals`:
- **Description**: An array or list of all medals for this app, or null if not yet loaded.
- **Type**: Array or List of `NewgroundsIO.models.objects.Medal` objects, or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.medals`.

---

### loadMedals(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads this app's medals from the server.

#### Parameters:
`callback`
- **Signature**: `callback(medals, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`medals`:
- **Description**: An array or list of all the medals belonging to this app.
- **Type**: Array or List of `NewgroundsIO.models.objects.Medal` objects
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['medals'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.medals`, and the `error` value.

---

### getMedalScore()
**Asynchronous**: No

#### Purpose:
Gets the cached total medal score.

#### Parameters:
None.

#### Returns:
`medalScore`:
- **Description**: The user's total medal score.
- **Type**: Integer
- **Required**
- **Notes**: **Not nullable.** [AppState](NewgroundsIO.AppState) defaults `medalScore` to `0`, and this getter only returns that property. Use `hasLoaded('medalScore')` to distinguish "not loaded yet" from "loaded and zero".

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.medalScore`.

> **Which cached getters are nullable, and why it isn't uniform.**
>
> The split is deliberate, and it follows the AppState defaults rather than any rule about
> getters. Every one of these getters is specified as a bare "return `core.appState.<property>`",
> so none of them can introduce a null that the state isn't already holding.
>
> | Getter | AppState default | Nullable |
> |---|---|---|
> | `getMedalScore()` | `0` | no |
> | `getHostApproved()` | `true` | no |
> | `getClientDeprecated()` | `false` | no |
> | `getGatewayVersion()` | `null` | **yes** |
> | `getCurrentVersion()` | `null` | **yes** |
> | `getMedals()` | `null` | **yes** |
> | `getScoreBoards()` | `null` | **yes** |
> | `getSaveSlots()` | `null` | **yes** |
>
> The first three all have a meaningful value before anything is loaded: a zero score, an app
> assumed approved, a build assumed current. So those are typed non-null. The rest have no
> sensible pre-load value, so they stay null until the server supplies one.
>
> **`hasLoaded()` is the "has this been loaded" test for both halves.** Don't add a null return
> to the first three just to signal not-loaded. That's a second way to express something
> `hasLoaded()` already answers, and in a typed language it forces every caller to unwrap a
> value that's never actually absent.

---

### loadMedalScore(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads the total number of points a user has earned by unlocking medals from Newgrounds.io-enabled content.

#### Parameters:
`callback`
- **Signature**: `callback(medalScore, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`medalScore`:
- **Description**: The user's total medal score.
- **Type**: Integer
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['medalScore'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.medalScore`, and the `error` value.

---

### getMedal(`medalId`)
**Asynchronous**: No

#### Purpose:
Returns the **Medal** model associated with the provided ID.

#### Parameters:
`medalId`
- **Description**: The ID of a medal associated with this app.
- **Type**: Integer
- **Required**

#### Returns:
`medal`:
- **Description**: The matching **Medal** model, or null if no match was found.
- **Type**: A `NewgroundsIO.models.objects.Medal` or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.

- If `core.appState.hasLoaded('medals')` is false:
  - Log a warning (for debugging) that no medal data has been loaded from the server.
  - Return null.

- Search the `core.appState.medals` array or list for a medal where `id` matches `medalId`.
- If a match is found, return that medal, otherwise return null.

---

## Game Content - Scoreboards
**Purpose**: Methods for accessing leaderboard/scoreboard data. Use these to display high scores and competitive rankings.

**When to use**: Load scoreboards when displaying leaderboard screens or when posting/viewing high scores.

---

### getScoreBoards()
**Asynchronous**: No

#### Purpose:
Gets this app's cached scoreboards, or null if not yet loaded.

#### Parameters:
None.

#### Returns:
`scoreBoards`:
- **Description**: The array or list of scoreboards for this app, or null if not yet loaded.
- **Type**: Array or List of `NewgroundsIO.models.objects.ScoreBoard` objects, or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.scoreBoards`.

---

### loadScoreBoards(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads this app's available scoreboards from the server.

#### Parameters:
`callback`
- **Signature**: `callback(scoreBoards, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`scoreBoards`:
- **Description**: The array or list of scoreboards for this app.
- **Type**: Array or List of `NewgroundsIO.models.objects.ScoreBoard` objects
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['scoreBoards'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.scoreBoards`, and the `error` value.

---

### getScoreBoard(`boardId`)
**Asynchronous**: No

#### Purpose:
Returns the **ScoreBoard** model associated with the provided ID.

#### Parameters:
`boardId`
- **Description**: The ID of a scoreboard associated with this app.
- **Type**: Integer
- **Required**

#### Returns:
`scoreBoard`:
- **Description**: The matching **ScoreBoard** model, or null if no match was found.
- **Type**: A `NewgroundsIO.models.objects.ScoreBoard` or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.

- If `core.appState.hasLoaded('scoreBoards')` is false:
  - Log a warning (for debugging) that no scoreBoard data has been loaded from the server.
  - Return null.

- Search the `core.appState.scoreBoards` array or list for a scoreboard where `id` matches `boardId`.
- If a match is found, return that scoreboard, otherwise return null.

---

## Game Content - Cloud Saves
**Purpose**: Methods for accessing cloud save slot data. Cloud saves allow players to sync their progress across devices.

**When to use**: Load save slots when implementing cloud save functionality or displaying save/load menus.

---

### getSaveSlots()
**Asynchronous**: No

#### Purpose:
Gets this app's cached cloud-save slots, or null if not yet loaded.

#### Parameters:
None.

#### Returns:
`saveSlots`:
- **Description**: An array or list of all cloud-save slots for this app, or null if not yet loaded.
- **Type**: Array or List of `NewgroundsIO.models.objects.SaveSlot` objects, or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.
- Return `core.appState.saveSlots`.

---

### loadSaveSlots(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Loads this app's available cloud-save slots from the server.

#### Parameters:
`callback`
- **Signature**: `callback(saveSlots, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`saveSlots`:
- **Description**: The array or list of save slots for the current user of this app.
- **Type**: Array or List of `NewgroundsIO.models.objects.SaveSlot` objects
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.
- Run `core.appState.loadData(['saveSlots'], ...)`. When it completes the resulting object will have an `error` property:
    - Extract the `error` value.
    - Run the callback with `core.appState.saveSlots`, and the `error` value.

---

### getSaveSlot(`slotId`)
**Asynchronous**: No

#### Purpose:
Returns the **SaveSlot** model associated with the provided ID.

#### Parameters:
`slotId`
- **Description**: The ID of a cloud-save slot associated with this app.
- **Type**: Integer
- **Required**

#### Returns:
`saveSlot`:
- **Description**: The matching **SaveSlot** model, or null if no match was found.
- **Type**: A `NewgroundsIO.models.objects.SaveSlot` or null
- **Required**

#### Behavior:
- If `core` is not set, throw an error.

- If `core.appState.hasLoaded('saveSlots')` is false:
  - Log a warning (for debugging) that no saveSlot data has been loaded from the server.
  - Return null.

- Search the `core.appState.saveSlots` array or list for a cloud-save slot where `id` matches `slotId`.
- If a match is found, return that cloud-save slot, otherwise return null.

---

## External (Cross-App) Data
**Purpose**: Read-only access to **another app's** medals, scores and cloud saves.

**When to use**: When you deliberately want somebody else's data. A shared medal wall across your own games, a combined leaderboard, or a sequel reading its prequel's save. For your own app, use the ordinary `loadMedals()` and `loadSaveSlots()` instead.

Four gateway components accept an `app_id` parameter: `Medal.getList`, `ScoreBoard.getScores`, `CloudSave.loadSlot` and `CloudSave.loadSlots`. The other app's owner must grant access in their Newgrounds project settings first, and the grant is one-way.

> **These results are never cached in `AppState`.** `AppState` describes the app this client is running as, and its session, medal score, host approval, and version have no foreign equivalent. Caching another app's medals there would replace the local list wholesale and mark it loaded, so `getMedals()` would start returning the wrong app's medals. `AppState.setValueFromResult()` rejects foreign results outright, and these methods are the supported way to reach them.
>
> This is also why there is no `app_id` parameter on `loadMedals()` and friends. Those exist to populate the caches, so a foreign variant would need a second cache keyed by app id, and every reader (`getMedals`, `getMedal`, `getSaveSlot`, `hasLoaded`) would grow an app id argument that is empty for almost every caller.

> **Everything returned carries `foreignAppId`, and writes on it are refused.** See `NewgroundsIO.BaseObject`. `Medal.unlock()`, `ScoreBoard.postScore()`, `SaveSlot.saveData()`, `SaveSlot.saveDataRaw()` and `SaveSlot.clearData()` all throw when called on a foreign object, because the components behind them accept no `app_id` and would send the foreign id against *your* app. Reads are unaffected: `SaveSlot.loadData()` works cross-app unchanged, and `ScoreBoard.getScores()` forwards the `app_id` the board was loaded with.
>
> The `SaveSlot` guards are the ones that really matter. Medal and scoreboard ids are globally unique, so an unguarded write to one would just be rejected. Slot ids are per-app **slot numbers**, though, and every app has a slot 1. Writing through a foreign slot would succeed, against your own save data.

Each method throws if `appId` is empty, or if it's this app's own ID. Passing your own ID is a programming error rather than a cross-app read, and it would otherwise behave like the ordinary load, except uncached.

---

### loadExternalMedals(`appId`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Load another app's medals.

#### Parameters:
`appId`
- **Description**: The other app's ID, which must have granted access.
- **Type**: String
- **Required**

`callback`
- **Description**: Called with `(medals, error)`. `medals` is an array or list of Medal models, each stamped with `foreignAppId`.
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Scope to call the callback in.
- **Optional**

#### Returns:
Nothing. Results arrive via the callback and are **not** cached.

#### Behavior:
- If `core` is not set, throw an error.
- If `appId` is empty, or equals this app's own `appId`, throw an error. This is a
  programming error (use `loadMedals()` for your own app's medals), not a cross-app read.

- Create a new `NewgroundsIO.models.components.Medal.getList` component and set its `app_id`
  to `appId`.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that
  receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `medals` array or list from the result and stamp each medal's
    `foreignAppId` with `appId`; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as
    parameters.

---

### loadExternalScores(`appId`, `boardId`, `filters`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Load scores from a scoreboard belonging to another app.

> You have to already know the board ID. `ScoreBoard.getBoards` does **not** accept an `app_id`, so there's no way to discover another app's boards at runtime. The ID has to come from that app's owner.

#### Parameters:
`appId`
- **Description**: The other app's ID, which must have granted access.
- **Type**: String
- **Required**

`boardId`
- **Description**: The scoreboard ID, which must belong to that app.
- **Type**: Number
- **Required**

`filters`
- **Description**: Optional `period` / `limit` / `skip` / `tag` / `social` / `user_id` / `user_name` filters, validated exactly as `ScoreBoard.getScores` validates them.

  `social` works here, and it's one of the better reasons to use this method at all. The friends list is a **site-wide** relation rather than a per-app one, so "me and my friends" means the same thing on another app's board, which is exactly what a shared leaderboard across a series of games needs. It still requires a session, since the gateway ignores `social` when it can't tell who you are.
- **Type**: Object
- **Optional**

`callback`
- **Description**: Called with `(scores, error)`.
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Scope to call the callback in.
- **Optional**

#### Returns:
Nothing. Results arrive via the callback and are **not** cached.

#### Behavior:
- If `core` is not set, throw an error.
- If `appId` is empty, or equals this app's own `appId`, throw an error. This is a
  programming error (use `loadScores()` for your own app's boards), not a cross-app read.

- Create a new `NewgroundsIO.models.components.ScoreBoard.getScores` component, set its
  `app_id` to `appId` and its `id` to `boardId`.
- Apply `filters` exactly as `ScoreBoard.getScores` validates them (see
  [Model Generation](Model-Generation)): `period` defaults to `'D'`; `limit` must be
  between 1 and 100 or the call throws; `skip` passes through unchanged; `social` is only
  honored with an active session; `tag` passes through; `user_id`/`user_name`/`user` collapse
  onto a single `user` parameter by that priority order.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that
  receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `scores` array or list from the result; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as
    parameters.

---

### loadExternalSaveSlots(`appId`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Load another app's cloud save slots.

#### Parameters:
`appId`
- **Description**: The other app's ID, which must have granted access.
- **Type**: String
- **Required**

`callback`
- **Description**: Called with `(saveSlots, error)`.
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Scope to call the callback in.
- **Optional**

#### Returns:
Nothing. Results arrive via the callback and are **not** cached.

#### Behavior:
- If `core` is not set, throw an error.
- If `appId` is empty, or equals this app's own `appId`, throw an error. This is a
  programming error (use `loadSaveSlots()` for your own app's slots), not a cross-app read.

- Create a new `NewgroundsIO.models.components.CloudSave.loadSlots` component and set its
  `app_id` to `appId`.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that
  receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `slots` array or list from the result and stamp each slot's
    `foreignAppId` with `appId`; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as
    parameters.

---

### loadExternalSaveSlot(`appId`, `slotId`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Load a single cloud save slot belonging to another app.

#### Parameters:
`appId`
- **Description**: The other app's ID, which must have granted access.
- **Type**: String
- **Required**

`slotId`
- **Description**: The slot number.
- **Type**: Number
- **Required**

`callback`
- **Description**: Called with `(saveSlot, error)`.
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Scope to call the callback in.
- **Optional**

#### Returns:
Nothing. Results arrive via the callback and are **not** cached.

#### Behavior:
- If `core` is not set, throw an error.
- If `appId` is empty, or equals this app's own `appId`, throw an error. This is a
  programming error (use `getSaveSlot()` for your own app's slots), not a cross-app read.

- Create a new `NewgroundsIO.models.components.CloudSave.loadSlot` component, set its
  `app_id` to `appId` and its `id` to `slotId`.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that
  receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `slot` value from the result and stamp its
    `foreignAppId` with `appId`; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as
    parameters.

---

## Server Utilities & Events
**Purpose**: Methods for server time synchronization, connectivity testing, and custom event tracking. These are utility functions for advanced features.

**When to use**: Use loadGatewayDateTime/Timestamp for time-sensitive features, sendPing for connection testing, and logEvent for custom analytics.

---

### loadGatewayDateTime(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Gets the current time on the Newgrounds.io server in ISO 8601 format

#### Parameters:
`callback`
- **Signature**: `callback(dateTime, error)`
- **Type**: Function
- **Required**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`dateTime`:
- **Description**: The ISO 8601 date string for the current server time.
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Gateway.getDatetime` component.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `datetime` value from the result; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as parameters.

---

### loadGatewayTimestamp(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Gets the current time on the Newgrounds.io server as a UNIX timestamp.

#### Parameters:
`callback`
- **Signature**: `callback(timestamp, error)`
- **Type**: Function
- **Required**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`timestamp`:
- **Description**: A UNIX timestamp representing the current server time.
- **Type**: Integer
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Gateway.getDatetime` component.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is null, extract the `timestamp` value from the result; otherwise use null.
  - Run the callback, passing that value, and either the `error` value, or null as parameters.

---

### loadGatewayDate(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Gets the current server time as your platform's **native date type**.

#### Parameters:
`callback`
- **Signature**: `callback(date, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`date`:
- **Description**: The current server time as a native date object, or null if the load failed.
- **Type**: Date (or your platform's equivalent), or null
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Notes:
- **Skip this method only if your language has no native date type.** Most callers want a date object they can format, compare, or do arithmetic on, rather than a string they have to parse. Leaving it out pushes that work onto every developer using your library.
- This is the third presentation of one underlying call. `loadGatewayDateTime`, `loadGatewayTimestamp` and `loadGatewayDate` all execute `Gateway.getDatetime` and differ only in what they hand back, so implement them as thin wrappers over one shared routine rather than three copies.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Gateway.getDatetime` component.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - If `error` is not null, run the callback with null for the date and return. Don't build a date out of a timestamp the server never sent.
  - Extract the `timestamp` value from the result. **It's in seconds**, so scale it to whatever unit your platform's date type expects, which for most is milliseconds.
  - Build a native date from it.
  - Run the callback, passing the date, and either the `error` value, or null as parameters.

---

### sendPing(`callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Sends a simple ping to the server. Used to make sure server is still responding. Also a good, low-impact option for keeping client sessions alive.

#### Parameters:
`callback`
- **Signature**: `callback(pong, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`pong`:
- **Description**: A simple string that says 'pong'
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Gateway.ping` component.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the word 'pong' **only when `error` is null**, and null for the pong otherwise, along with the `error` value or null.

> **`pong` is not a success signal.** Returning 'pong' alongside an error tells the caller the
> server answered when it did not, which defeats the only purpose this method has. `error` is the
> signal; `pong` is a pleasantry.

---

### logEvent(`eventName`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Logs a custom event to the server, which can be viewed from a stats page in your Newgrounds project.

#### Parameters:
`eventName`
- **Description**: The name of the event, as defined in your Newgrounds project.
- **Type**: String
- **Required**

`callback`
- **Signature**: `callback(error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Event.logEvent` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `event_name` property to `eventName`.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing either the `error` value, or null as parameters.

> **This callback's only parameter is the error, so getting it wrong is total.** A method that
> reports nothing but an outcome has no value to fall back on: leave `error` null when no response
> arrived, and the caller is told the event was logged when nothing left the machine.

---

## URL Navigation
**Purpose**: Methods for opening or retrieving various URLs related to your app and Newgrounds. Each has an `open*` variant (opens in browser) and a `load*` variant (retrieves URL for custom handling).

**When to use**: Use these to direct users to official versions, author pages, or Newgrounds itself. The `open*` methods must be called from user input events in web browsers to avoid popup blockers.

**Important**: In web-based apps, all `open*` methods must be called from user click events or browsers will block them as unwanted popups.

---

### openOfficialUrl(`target`, `logEvent`)
**Asynchronous**: No

#### Purpose:
Opens a web URL where the most recent/official version of this app can be found in a new browser window. (Use this when `getClientDeprecated()` is true or `getHostApproved()` is false to direct the user to the best version available.)

In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup.

#### Parameters:
`target`
- **Description**: The browser window target for opening the URL.
- **Type**: String
- **Optional**
- **Default Value**: _blank

`logEvent`
- **Description**: If true, an event for opening this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadOfficialUrl` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `browserTarget` property to `target`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to true.
- Call `core.executeComponent(component, null)` to execute it. Since `redirect` is true, the browser will open the URL in a new window and no callback will be triggered.

---

### loadOfficialUrl(`logEvent`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Retrieves the URL where the most recent/official version of this app can be found without opening a browser window. Use this when you want to handle the URL opening yourself (or test before opening).

#### Parameters:
`logEvent`
- **Description**: If true, an event for loading this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

`callback`
- **Signature**: `callback(url, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`url`:
- **Description**: The URL that should be opened
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadOfficialUrl` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to false.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the result's `url` when `error` is null, and **null for the url otherwise**, along with the `error` value or null.

---

### openAuthorUrl(`target`, `logEvent`)
**Asynchronous**: No

#### Purpose:
Opens the URL the author has set as their 'home' page in a new browser window. Useful tool for being able to always send users to your current home even in copies of this app you can't push updates to.

In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup.

#### Parameters:
`target`
- **Description**: The browser window target for opening the URL.
- **Type**: String
- **Optional**
- **Default Value**: _blank

`logEvent`
- **Description**: If true, an event for opening this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadAuthorUrl` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `browserTarget` property to `target`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to true.
- Call `core.executeComponent(component, null)` to execute it. Since `redirect` is true, the browser will open the URL in a new window and no callback will be triggered.

---

### loadAuthorUrl(`logEvent`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Retrieves the URL the author has set as their 'home' page without opening a browser window. Use this when you want to handle the URL opening yourself.

#### Parameters:
`logEvent`
- **Description**: If true, an event for loading this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

`callback`
- **Signature**: `callback(url, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`url`:
- **Description**: The URL that should be opened
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadAuthorUrl` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to false.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the result's `url` when `error` is null, and **null for the url otherwise**, along with the `error` value or null.

---

### openMoreGames(`target`, `logEvent`)
**Asynchronous**: No

#### Purpose:
Opens the URL the author has set as their 'More Games' page in a new browser window. Useful tool for being able to always send users to your current game library (or a sponsor's library) even in copies of this app you can't push updates to.

In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup.

#### Parameters:
`target`
- **Description**: The browser window target for opening the URL.
- **Type**: String
- **Optional**
- **Default Value**: _blank

`logEvent`
- **Description**: If true, an event for opening this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadMoreGames` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `browserTarget` property to `target`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to true.
- Call `core.executeComponent(component, null)` to execute it. Since `redirect` is true, the browser will open the URL in a new window and no callback will be triggered.

---

### loadMoreGames(`logEvent`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Retrieves the URL the author has set as their 'More Games' page without opening a browser window. Use this when you want to handle the URL opening yourself.

#### Parameters:
`logEvent`
- **Description**: If true, an event for loading this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

`callback`
- **Signature**: `callback(url, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`url`:
- **Description**: The URL that should be opened
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadMoreGames` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to false.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the result's `url` when `error` is null, and **null for the url otherwise**, along with the `error` value or null.

---

### openNewgrounds(`target`, `logEvent`)
**Asynchronous**: No

#### Purpose:
Opens Newgrounds.com in a new browser window.

In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup. Useful for tracking how many visitors you send our way (and we certainly appreciate them all!)

#### Parameters:
`target`
- **Description**: The browser window target for opening the URL.
- **Type**: String
- **Optional**
- **Default Value**: _blank

`logEvent`
- **Description**: If true, an event for opening this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadNewgrounds` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `browserTarget` property to `target`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to true.
- Call `core.executeComponent(component, null)` to execute it. Since `redirect` is true, the browser will open the URL in a new window and no callback will be triggered.

---

### loadNewgrounds(`logEvent`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Retrieves the Newgrounds.com URL without opening a browser window. Use this when you want to handle the URL opening yourself.

#### Parameters:
`logEvent`
- **Description**: If true, an event for loading this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

`callback`
- **Signature**: `callback(url, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`url`:
- **Description**: The URL that should be opened
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadNewgrounds` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `log_stat` property to `logEvent`.
- Set the component's `redirect` property to false.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the result's `url` when `error` is null, and **null for the url otherwise**, along with the `error` value or null.

---

### openReferral(`referralName`, `target`, `logReferral`)
**Asynchronous**: No

#### Purpose:
Opens a custom URL using a referral name in a new browser window.

In web-based apps, this must be called from an input event, or the browser security will block it as an unwanted popup.

#### Parameters:
`referralName`
- **Description**: The name of the referral, as defined in your Newgrounds project.
- **Type**: String
- **Required**

`target`
- **Description**: The browser window target for opening the URL.
- **Type**: String
- **Optional**
- **Default Value**: _blank

`logReferral`
- **Description**: If true, an event for opening this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

#### Returns:
Nothing.

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadReferral` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `browserTarget` property to `target`.
- Set the component's `log_stat` property to `logReferral`.
- Set the component's `redirect` property to true.
- Call `core.executeComponent(component, null)` to execute it. Since `redirect` is true, the browser will open the URL in a new window and no callback will be triggered.

---

### loadReferral(`referralName`, `logReferral`, `callback`, `thisArg`)
**Asynchronous**: Yes

#### Purpose:
Retrieves a custom URL using a referral name without opening a browser window. Use this when you want to handle the URL opening yourself.

#### Parameters:
`referralName`
- **Description**: The name of the referral, as defined in your Newgrounds project.
- **Type**: String
- **Required**

`logReferral`
- **Description**: If true, an event for loading this URL will be logged on the server. This can be viewed from a stats page in your Newgrounds project.
- **Type**: Boolean
- **Optional**
- **Default Value**: true

`callback`
- **Signature**: `callback(url, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing.

#### Callback Parameters:
`url`:
- **Description**: The URL that should be opened
- **Type**: String
- **Required**

`error`:
- **Description**: A model containing any errors that occurred during loading, or null if everything succeeded.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Optional**
- **Default Value**: null

#### Behavior:
- If `core` is not set, throw an error.

- Create a new `NewgroundsIO.models.components.Loader.loadReferral` component.
- Set the component's `host` property to `core.appState.host`.
- Set the component's `log_stat` property to `logReferral`.
- Set the component's `redirect` property to false.
- Call `core.executeComponent(component, onComplete)` where `onComplete` is a callback that receives the response when execution completes:
  - Resolve the `error` across all three failure layers, per [Reading a component's outcome](#reading-a-components-outcome-the-three-failure-layers).
  - Run the callback, passing the result's `url` when `error` is null, and **null for the url otherwise**, along with the `error` value or null.

---

## Private Static Methods
These are methods hidden from other scripts.

### startKeepAliveTimer()

#### Purpose: 
Calls `keepAlive` once every `KEEP_ALIVE_TIME` seconds to prevent sessions from expiring.  If your platform doesn't support timers or intervals, you can leave this method out and instruct your users to call `keepAlive()` in their game loops. This should only be called once!

#### Returns:
Nothing.

#### Behavior:
- If a previous keepAlive timer exists, return. 
- Otherwise, create a new timer that executes `keepAlive` every `KEEP_ALIVE_TIME` seconds.

#### Notes:
- When this is implemented, the timer is the only thing spacing the pings, so `keepAlive()` needs no throttle of its own and [`lastKeepAliveTime`](#lastkeepalivetime) is unused. Implement one or the other, not both.
- `init()` calls this automatically when it's present. If you leave it out, tell developers to call `keepAlive()` from their main loop. `keepAlive()` throttles itself using `lastKeepAliveTime`, so calling it every frame is fine.

---

### startMedalUnlockRetryTimer()

#### Purpose:
Calls `retryPendingMedalUnlocks()` once every `MEDAL_UNLOCK_RETRY_TIME` seconds, so an unlock that
never reached the gateway is recovered without the game having to ask again. Same shape as
[`startKeepAliveTimer()`](#startkeepalivetimer) above, and the same platform caveat: if your
platform has no timers, leave this out and have developers call `retryPendingMedalUnlocks()` from
their game loop. This should only be called once!

#### Returns:
Nothing.

#### Behavior:
- If a previous retry timer exists, return.
- Otherwise, create a new timer that executes `retryPendingMedalUnlocks()` every `MEDAL_UNLOCK_RETRY_TIME` seconds.

#### Notes:
- `init()` calls this automatically when it's present.