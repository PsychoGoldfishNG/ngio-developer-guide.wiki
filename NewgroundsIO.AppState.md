# AppState

## Namespace:
`NewgroundsIO`

## Overview

The **AppState** object stores and manages application data loaded from the server. It serves as a single point of access for the most recent state of values and objects, using observer patterns to keep data synchronized without storing objects directly in core or wrapper components.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms


## Design Goals
- **Persistent** - Maintains up-to-date application data available throughout the current session.
- **Predictable Values** - Objects are cast to predictable types to minimize abstraction.
- **Single Setter Method** - The `setValueFromResult()` method handles all value updates, typecasting, and observer patterns.

---

## Where it sits

`AppState` is [Core](NewgroundsIO.Core.md)'s local cache of server data — medals, scoreboards,
save slots, the session, gateway metadata. `Core` creates one in its constructor and calls
`setValueFromResult()` as responses arrive;
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md) routes result data through it;
[NGIO](NGIO.md)'s `get…` / `load…` methods read and refresh it. It produces
[SessionStatus](NewgroundsIO.SessionStatus.md) snapshots and raises
[Errors](NewgroundsIO.Errors.md) codes.

Build order: step 8 — see [Home → Recommended Build Order](Home.md#recommended-build-order).
Depends on `Core`, the object factory, `Errors` and `SessionStatus`. Mutually referential with
`Core` (its constructor builds one), so neither lands strictly before the other.

---

## Static Read-only Properties:
These are properties that can be read globally, by any script, without creating an object first. They cannot be modified.

### `dataProperties`
- **Description**: An array or list containing the property names of app state data that needs to be loaded from the server.
- **Type**: Array or List
- **Value**: An array or list with the following values
```
    [
        'gatewayVersion',
        'currentVersion',
        'hostApproved',
        'saveSlots',
        'scoreBoards',
        'medals',
        'medalScore'
    ]
```

---

## Public Properties:
These properties can be read and modified by other scripts.

### passportIsOpen
- **Description**: Set to true when a user opens Newgrounds Passport in a new window. This helps `getSessionStatus()` determine what status code to return.
- **Type**: Boolean
- **Default Value**: false

---

## Read-only Properties
These are properties other scripts can access but should not modify directly. They are populated from server results via `setValueFromResult()`.

> **`session` is the exception.** It is genuinely mutable, and the library writes to it from
> several places: `Core`'s session-id setter assigns `session.id`, `clearSession()` and
> `invalidateSession()` reset it, and a successful `App.checkSession` / `App.startSession` result
> sets `session.verified` (through `setValueFromResult()`). Treat the rest of the list as
> read-only; treat `session` as shared state that several parts of the library update.

### host
- **Description**: The domain hosting this app if it is running in a web browser, or "N/A" if unknown.
- **Type**: String
- **Default Value**: N/A

### sessionStorageKey
- **Description**: A unique key used to avoid naming collisions when saving session IDs.
- **Type**: String
- **Default Value**: null

### core
- **Description**: This object handles all of the complex data validation, network communication and observer-style object updates. Used to get the App ID.
- **Type**: A `NewgroundsIO.Core` instance.

### session
- **Description**: An object that manages the current client session.
- **Type**: A `NewgroundsIO.models.objects.Session` object.
- **Default Value**: A new `NewgroundsIO.models.objects.Session` instance.

### gatewayVersion
- **Description**: The current version of the API gateway/endpoint script (uses XX.XXX.XXX format).
- **Type**: String
- **Default Value**: null

### currentVersion
- **Description**: The latest production version of this project as set in your Newgrounds project. Should be an XX.XXX.XXXX style version number.
- **Type**: String
- **Default Value**: null

### clientDeprecated
- **Description**: Is set to true if the local version sent to the server doesn't match the version set in the Newgrounds project.
- **Type**: Boolean
- **Default Value**: false
- **Note**: This flag only carries meaning once the developer using the library has both defined a version in their Newgrounds project's "Version Control" settings *and* passed that build to `core.buildVersion`. If the project has no version configured, `core.buildVersion` should be left null — the server compares the two, and sending a build version with nothing to compare it against can set this flag to `true` for a deprecation that isn't real.

### hostApproved
- **Description**: Is set to false if the site hosting this app isn't allowed in the Newgrounds project settings.
- **Type**: Boolean
- **Default Value**: true

### saveSlots
- **Description**: An array or list of SaveSlot objects, or null if the *CloudSave.loadSlots* is never called.
- **Type**: An array or list of `NewgroundsIO.models.objects.SaveSlot` objects.
- **Default Value**: null

### scoreBoards
- **Description**: An array or list of ScoreBoard objects, or null if the *ScoreBoard.getBoards* is never called.
- **Type**: An array or list of `NewgroundsIO.models.objects.ScoreBoard` objects.
- **Default Value**: null

### medals
- **Description**: An array or list of Medal objects, or null if the *Medal.getList* is never called.
- **Type**: An array or list of `NewgroundsIO.models.objects.Medal` objects.
- **Default Value**: null

### medalScore
- **Description**: The total medal score points earned by the user, or null if *Medal.getMedalScore* or *Medal.unlock* has never been called.
- **Type**: Number
- **Default Value**: 0

---

## Private Properties 
These are properties only used internally by this object.

### dataLoaded
- **Description**: An array or list of data properties that have been loaded from the server (such as 'currentVersion', 'scoreBoards', 'medalScore', etc.).
- **Type**: Array or List
- **Default Value**: Empty array or list

---

## Constructor(core)

#### Purpose: 
Initializes the AppState object and attaches a reference to the related **Core** object. Looks for any existing session ID values, and extracts the host domain if this app is hosted on the web.

#### Parameters:
`core`
- **Description**: The **Core** instance we are tracking the app state of.
- **Type**: `NewgroundsIO.Core`
- **Required**

#### Behavior:

- Save the provided `core`.
- Set `session` to  new `NewgroundsIO.models.objects.Session` model.
- Set `sessionStorageKey` to a unique value, using the App ID, for example:
  'ngio-saved-session-id-for-<`core.appId`>'
  - **Note**: It is very important for storage keys to contain the App ID! Apps hosted on the same host as other public uploads all tend to write local values to the same space. If you simply called it 'ngio-saved-session-id', every single game using your library would write to the same value, breaking saved sessions across other games.

- Using `sessionStorageKey`, check to see if a session ID has been saved.
  - If so:
    - Save it to the `id` property of our `session` model.
  - Otherwise:
    - Check if this app is hosted on the web. If so:
      - Attempt to extract the `ngio_session_id` parameter in the hosted URL's query string. If this value exists:
        - Save it to the `id` property of our `session` model.
        - **Also** save it to the `preauthenticatedId` property of the same model. Both are set — they are not alternatives. `isPreauthenticated()` compares them, and that comparison is what distinguishes a session handed to the app by its host page (a player already signed in on Newgrounds, who should not be shown a login prompt) from one the app started itself. Set only `id` and the app prompts a player who is already logged in.

- Check if this app is running in a web browser. If so:
  - Check the URL to see how this is hosted. (The host URL will start with **http** for web hosted, and **file** if running locally).
  - If the app is web hosted:
    - Extract the host domain (`uploads.ungrounded.net`, for example) and save it to our `host` value.
  - If the app is running locally:
    - Set our `host` value to `localhost` (all lowercase).

---

## Public API 
These are methods other scripts can access.

### loadData(propertyNames, callback, thisArg)

#### Purpose:
Loads requested state data from the server in a single request.

**Note**: `saveSlots` and `medalScore` are session-gated. Called before obtaining a session with an attached user, the gateway *refuses those components individually* while the request around them succeeds — so the callback receives an `error` (code 102 with no session at all, code 110 with a guest session), not an empty result. `medals` still loads, but without unlock status. See the Behavior section: reporting this as "no saves" rather than "not signed in" is the failure mode the three-level check exists to prevent.

#### Parameters:
`propertyNames`
- **Description**: An array or list of AppState properties we want to load. Values must exist in the `dataProperties` list.
- **Type**: Array or List
- **Required**

`callback`
- **Signature**: `callback(appState, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to use as `this`/`self` when invoking the callback.
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Results are delivered through the callback.

#### Behavior:
- If `propertyNames` is empty, throw an error.
- If `propertyNames` contains any values that don't exist in the `dataProperties` list, throw an error.

- For each property name:

  - Create and configure the matching **Component** model:

    - If the property name is `gatewayVersion` use a `NewgroundsIO.models.components.Gateway.getVersion` object.

    - If the property name is `currentVersion` use a `NewgroundsIO.models.components.App.getCurrentVersion` object.
      - Set its `version` property to `core.buildVersion`

    - If the property name is `hostApproved` use a `NewgroundsIO.models.components.App.getHostLicense` object.
      - Set its `host` property to our local `host` value

    - If the property name is `saveSlots` use a `NewgroundsIO.models.components.CloudSave.loadSlots` object.

    - If the property name is `medals` use a `NewgroundsIO.models.components.Medal.getList` object.

    - If the property name is `medalScore` use a `NewgroundsIO.models.components.Medal.getMedalScore` object.

    - If the property name is `scoreBoards` use a `NewgroundsIO.models.components.ScoreBoard.getBoards` object.

  - Use `core.queueComponent()` to add the new component to the execute list.

- Run `core.executeQueue()`. Its callback hands you a single **`NewgroundsIO.models.objects.Response`** model, or nothing at all.

  - Set an `error` value to null.

  - **A request can fail at three independent levels, and all three have to be checked.** Checking only one of them reports a failed load as a successful empty one. Every `error` you set below is a **`NewgroundsIO.models.objects.Error`** model — the same type the gateway sends, and the same type [`NewgroundsIO.Errors.getError()`](NewgroundsIO.Errors.md) returns. It is never a bare string or an ad-hoc object. Two of its fields matter here: `code` (an integer, one of the `NewgroundsIO.Errors` constants) and `message` (a string); `getError(code)` fills both in from the code table for you.

    - **Transport** — no response object at all. Nothing reached the gateway, or nothing came back.
      - Set the `error` value to a fresh `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE)`.

    - **Envelope** — the response has an `error` property, or its `success` is not true. The request as a whole was rejected and no component ran.
      - Set the `error` value to the response's own `error` property, unchanged. The response parser has already cast it into an `Error` model — pass that model straight through; do not copy its `code`/`message` into a new one. If `success` is not true but `error` is somehow absent, fall back to `getError(NewgroundsIO.Errors.INVALID_RESPONSE)`.

    - **Component** — the response succeeded, but an individual result inside it did not. This is the ordinary shape of "you are not logged in": a request for `saveSlots` or `medalScore` without a session returns `{"success":true,"result":[{"component":"CloudSave.loadSlots","data":{"success":false,"error":{"code":110,...}}}]}`.
      - Set the `error` value to `firstResultError(response)` (spec below). It returns the first failed component's `error` model, or null if every component succeeded.

  - Fire the `callback` using this **AppState** instance, and the `error` value (or null if no value) as parameters.

> **Why `resultList`, and never the scalar `result`, here.** `loadData` builds its request by queuing components and calling `core.executeQueue()`, which always sends the queue as an execute **list** — even when you asked for a single property. The gateway mirrors that shape, so the response in this callback always carries its results as `resultList` (an array or list; a single entry is normal and expected). The scalar `result` shape only comes back from `core.executeComponent()`, which `loadData` never calls.

> **Partial failure is not total failure.** The components that *did* succeed are still cached, so `hasLoaded()` reports which properties actually arrived. `loadData`'s callback carries just one `error` — narrowed down by `firstResultError()` — but `resultErrors()` returns the whole set, one `{component, error}` pair per failed component, for a caller that needs to act on each.

---

### resultErrors(response)

#### Purpose:
Lists every component inside an otherwise-successful `response` that reported a failure of its own. One request can carry several components, so "did it work?" is a question *per component* — a caller told only that "something failed" cannot tell whether to retry, prompt for a login, or carry on with the parts that loaded.

Safe to call directly on any `NewgroundsIO.models.objects.Response`, including one returned by `core.executeComponent()`.

#### Parameters:
`response`
- **Description**: A response model, or null.
- **Type**: `NewgroundsIO.models.objects.Response` or null
- **Required**

#### Returns:
An array or list of `{component, error}` pairs — `component` is the dotted component path (e.g. `"CloudSave.loadSlots"`), `error` is a `NewgroundsIO.models.objects.Error` model. Empty when every component succeeded, **and** when the response never got far enough to carry components (it is null, or its `success` is not true) — transport and envelope failures are the caller's to handle, not this method's.

#### Behavior:
- Start with an empty array or list.
- If `response` is null or its `success` is not true, return the empty array or list.
- Collect the results: use `resultList` if it is set, otherwise the scalar `result` as a one-item array or list, otherwise nothing. `loadData` always produces `resultList`; a single-component response from `executeComponent()` uses `result` — read whichever is populated.
- For each result, skipping any that are null:
  - If its `success` is not true, append a `{component, error}` pair — the result's own `error`, or `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE)` if it reports failure without one. Test `success`, not `error`: a refused component is not obliged to carry an error object, and testing only `error` lets that case through as a success.
- Return the array or list.

---

### firstResultError(response)

#### Purpose:
Returns the first component-level failure in a `response`, or null if every component succeeded. A thin wrapper over `resultErrors()` that lets a `(value, error)` callback — `loadData`'s, and anything built on it — keep that shape instead of having to take an array or list.

#### Parameters:
`response`
- **Description**: A response model, or null.
- **Type**: `NewgroundsIO.models.objects.Response` or null
- **Required**

#### Returns:
A `NewgroundsIO.models.objects.Error` model, or null.

#### Behavior:
- Call `resultErrors(response)`.
- If the result is empty, return null.
- Otherwise return the `error` of its first entry.

---

### hasLoaded(propertyName)

#### Purpose:
Indicates if a specified value has been loaded from the server. Used to inform developers when they try to use this object without first populating it.

#### Parameters:
`propertyName`
- **Description**: A key matching the name of one of our state properties, for example 'medals', 'scoreBoards', 'currentVersion', etc.
- **Type**: String
- **Required**

#### Returns:
Boolean - True if the requested `propertyName` property has been loaded.

#### Behavior:
- Check if the `propertyName` string exists in the `dataProperties` list.
  - If it doesn't, throw an error.

- Check if the `propertyName` string exists in the `dataLoaded` list.
  - If it does, return true.
  - Otherwise, return false.

---

### getSessionStatus()

#### Purpose: 
Checks the App state properties to determine the status of the current client session.

#### Returns:
A `NewgroundsIO.SessionStatus` object.

#### Behavior: 
- Create a new `NewgroundsIO.SessionStatus` object named `sessionStatus`.

- Check the `session` model...

  - If `session` has no `id`:
    - Return `sessionStatus` as-is (this is an uninitialized session).

  - If the `expired` property of `session` is true:
      - Run the `onSessionCleared()`.
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.EXPIRED`. (We are resetting to an uninitialized state, but want to inform the calling script that the session has expired)
      - Return `sessionStatus`.

  - If `session` has an `error` value:
    - If the `code` value of the `error` is `NewgroundsIO.Errors.EXPIRED_SESSION`:
      - Run the `onSessionCleared()`.
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.EXPIRED`. (The server rejected this session id outright. Report `EXPIRED` rather than a generic `ERROR`, so the caller can tell "start over" apart from "something broke")
      - Return `sessionStatus`.

    - If the `code` value of the `error` is `NewgroundsIO.Errors.CANCELLED_SESSION`:
      - Run the `onSessionCleared()`.
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.LOGIN_CANCELLED`. (We are resetting to an uninitialized state, but want to inform the calling script that the user cancelled the login)
      - Return `sessionStatus`.

    - Otherwise:
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.ERROR`.
      - Set the `error` value of `sessionStatus` to the `error` from `session`.
      - Return `sessionStatus`.

  - If the `user` property of `session` is set:
      - Set the `user` value of `sessionStatus` to the `user` from `session`.
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.LOGGED_IN`. (The user has logged in and this session can be used for everything!)
      - Return `sessionStatus`.

  - If `session.isPreauthenticated()` is true:
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.SESSION_ID_PROVIDED`. (The id was supplied externally — typically by a Newgrounds.com embed — and hasn't been validated yet)
      - Return `sessionStatus`.

      > This branch must come **before** the `passport_url` check below. A pre-authenticated
      > session has no passport URL yet, so without it the app would report `UNVERIFIED` and
      > prompt an already-authenticated player to log in.

  - If the `passport_url` value of `session` is not set:
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.UNVERIFIED`. (We have a session ID, but haven't verified it with `App.checkSession`)
      - Return `sessionStatus`.
  
  - If `passportIsOpen` is true:
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.WAITING_FOR_PASSPORT`. (We have a valid session, but are waiting for the user to finish logging in to attach a `user` to it)
      - Return `sessionStatus`.

  - Otherwise:
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.NOT_LOGGED_IN`. (We have a valid session, but the user will need to log in to attach a `user` to it)
      - Return `sessionStatus`.

---

### setValueFromResult(resultObject)

#### Purpose: 
Checks the provided result object and assigns it to the appropriate property if applicable. 

Uses observer-style patterns whenever possible to update existing objects instead of replacing them. All object models should have an `importFromObject()` method for this purpose (inherited from BaseObject).

#### Parameters:
`resultObject`
- **Description**: A result model extended from the **baseResult** class.
- **Type**: A `NewgroundsIO.models.baseResult` object.
- **Required**

#### Returns:
Nothing.

#### Behavior:
- Read the `resultObject`'s `objectName` property. For a result this is the COMPONENT path that produced it - "Medal.unlock", not "Medal.unlockResult".

- If the name is "Gateway.getVersion"
   - Set `gatewayVersion` to the `resultObject`'s `version` property.
   - Call `markLoaded('gatewayVersion')`.
    
- If the name is "App.checkSession" or "App.startSession"
  - If `resultObject` has no `session` value, stop here. A rejected check/start call still
    reaches this method with no `session` payload, and the existing cached session (if any)
    must be left exactly as it was — falling through with no guard would either throw
    (nothing to update, on a first check) or incorrectly mark a stale, untouched session
    `verified` based on old state.
  - If the `session` property hasn't been set yet:
    - Set `session` to the `resultObject`'s `session` property.
    - **Do not call `markLoaded('session')`.** `'session'` is not in `dataProperties`, and `markLoaded` throws on any name outside that list. Session readiness is tracked by the session model's own `verified` flag, not by the loaded-data list.
  - Otherwise:
    - Use `session`'s `importFromObject()` method with `resultObject`'s `session` property.
  - If the session is not expired and has no error:
    - Set `session`'s `verified` property to true.
    
- If the name is "App.getCurrentVersion":
  - Set the `currentVersion` property to `resultObject`'s `current_version` value.
  - Set the `clientDeprecated` property to `resultObject`'s `client_deprecated` value.
  - Call `markLoaded('currentVersion')` only. **Not `markLoaded('clientDeprecated')`** — it is not in `dataProperties` and would throw. Both values arrive from the same component, so `currentVersion` being loaded already implies `clientDeprecated` is too.

- If the name is "App.getHostLicense":
  - Set the `hostApproved` property to `resultObject`'s `host_approved` value.
  - Call `markLoaded('hostApproved')`.

> **Results describing another app's data must be rejected outright.** Four components
> accept an `app_id` parameter, letting an approved app read a *different* app's data:
> `Medal.getList`, `ScoreBoard.getScores`, `CloudSave.loadSlot` and `CloudSave.loadSlots`.
> Their results echo that id back in an `app_id` property, and leave it empty for ordinary
> local calls — so the server identifies foreign data for you, and no request-to-response
> correlation is needed.
>
> Before applying any branch below, check for that. This object models **one** app: the one
> the client is running as. Caching a foreign medal list would replace the local list
> wholesale and mark it loaded, so `getMedals()` would hand the game somebody else's medals
> as its own. The same applies to save slots, where the corruption is silent and persists
> for the rest of the session.
>
> The caller still receives the foreign result normally — it is only barred from these
> caches. The session bookkeeping at the end still runs either way, since it concerns who
> is signed in rather than which app the payload described.

> **A failed component still arrives here.** When a call fails, the server returns a
> result model carrying an error and *no payload* — a rejected `Medal.unlock` has no
> `medal`, a rejected `Medal.getList` has no `medals`. Every branch below therefore has
> to check its payload before caching or merging it.
>
> This is not defensive padding. Skipping the check produces a null dereference on any
> rejected medal unlock, and if that exception escapes `setValueFromResult()`, everything
> after it is skipped too — including the session bookkeeping at the end, and in a batched
> request, every remaining result. The developer then sees a generic "invalid response
> from server" instead of the real message the gateway sent.

> **The three list results are complete snapshots, merged by `id` in place.**
> `CloudSave.loadSlots`, `Medal.getList` and `ScoreBoard.getBoards` each return the app's
> *entire* set of that thing on every call — the same `id`s, the same count. An empty save
> slot is still in the list (a `SaveSlot` with a null `url`), not an omission — so "the
> lookup loaded two slots with data" means two entries in the full list gained a non-null
> `url`, not that the response held only two entries.
>
> On a refresh (the **Otherwise** branches below) every incoming entry therefore matches a
> cached one by `id`, and the match loop covers the whole list — there is nothing left
> unmatched. Each match is applied with `importFromObject()`, which **overwrites every
> field**: a slot filled or cleared on another device, a newly unlocked medal, changed board
> metadata all land, and no stale value is carried over. Updating the cached objects in place
> rather than swapping the array or list keeps any reference the game already holds — `getSaveSlot(2)`,
> a medal bound to a HUD — pointing at live data.
>
> An `id` on one side but not the other is outside what this loop does. That only happens
> when the set itself changes mid-session (e.g. the app's save-slot count is changed, or a
> medal is added), which warrants re-initialising.

- If the name is "CloudSave.loadSlots":
  - **If `resultObject` has no `slots` value, stop here.** The call failed; caching
    nothing and marking the property loaded would make `hasLoaded('saveSlots')` answer
    true for data that never arrived.
  - If the `saveSlots` property hasn't been set yet:
    - Set the `saveSlots` property to `resultObject`'s `slots` value.
    - Call `markLoaded('saveSlots')`.

  - Otherwise (see the snapshot note above):
    - For every slot in `resultObject`'s `slots`, find the cached **SaveSlot** with the same
      `id` and update it with `importFromObject()`. Do not replace the `saveSlots` array or list.

- If the name is "CloudSave.loadSlot", "CloudSave.setData" **or** "CloudSave.clearSlot":

  - Do the following only if the `saveSlots` property has been set (we expect people to load the slot list before saving to it) **and `resultObject` has a `slot` value**:
    - Find the **SaveSlot** that has the same `id` as the `slot` in `resultObject` and use `importFromObject()` to update it with the new values.

  > All three components return the same `slot` payload and are handled identically.
  > Leaving one out causes stale slot metadata (size/timestamp/url) in cached state.

- If the name is "Medal.getList":
  - **If `resultObject` has no `medals` value, stop here** (see the note above).
  - If the `medals` property hasn't been set yet:
    - Set the `medals` property to `resultObject`'s `medals` value.
    - Call `markLoaded('medals')`.

  - Otherwise (see the snapshot note above):
    - For every medal in `resultObject`'s `medals`, find the cached **Medal** with the same
      `id` and update it with `importFromObject()`. Do not replace the `medals` array or list.

- If the name is "Medal.getMedalScore":
  - Set the `medalScore` property to `resultObject`'s `medal_score` value.
  - Call `markLoaded('medalScore')`.

- If the name is "Medal.unlock", we'll need to update the affected medal in our `medals` list, and store the updated medal score:

  - **If `resultObject` has no `medal` value, stop here.** The unlock was rejected — an
    unknown medal id, or no session. Reading `medal.id` at that point is the null
    dereference described above, and `medal_score` will be sitting at its `0` default,
    so applying it would wipe the cached total.

  - Set the `medalScore` property to `resultObject`'s `medal_score` value.
  - Call `markLoaded('medalScore')`.

  - Do the following only if the `medals` property has been set (we expect people to have loaded the medal list before unlocking them):

    - Find the **Medal** that has the same `id` as the `medal` in `resultObject` and use `importFromObject()` to update it with the new values.

- If the name is "ScoreBoard.getBoards":
  - **If `resultObject` has no `scoreboards` value, stop here** (see the note above).
  - If the `scoreBoards` property hasn't been set yet:
    - Set the `scoreBoards` property to `resultObject`'s `scoreboards` value.
    - Call `markLoaded('scoreBoards')`.
  
  - Otherwise (see the snapshot note above):
    - `resultObject`'s `scoreboards` is an array or list of `NewgroundsIO.models.objects.ScoreBoard` objects.
    - For every board in it, find the cached **ScoreBoard** with the same `id` and update it
      with `importFromObject()`. Do not replace the `scoreBoards` array or list.

- Always:
  - Determine if we should be saving the current session ID:
    - Check if `session`'s `remember` property is true. If so:
      - Save the `id` value of `session` locally. If you are required to provide an expiration time, set it to 30 days from now.
  - If `passportIsOpen` is true, try to determine if it's still open:
    - Check the `session` object and set `passportIsOpen` to false if any of these conditions are met, testing them **as a single if/else-if chain rather than three separate checks**:
      - `session` is null, or has no `id` value (session has likely been reset).
      - `expired` value of `session` is true (session expired).
      - `session` has a valid `user` value (login process is complete).

    > The chain matters. The first condition is true precisely when there is no
    > `session` object to interrogate, so testing the other two independently reads
    > properties off null — which is exactly what happens when a login is cancelled
    > while Passport is open.
      
**Note**: In strictly typed languages, the above cases may need to cast the `resultObject` to a specific result model. For example, if `objectName` is *App.checkSession*, you may need to cast it to a `NewgroundsIO.models.results.App.checkSessionResult` instance to access its specific properties.

---

### onSessionCleared()

#### Purpose:
Clears any session-specific information from the various values and objects we are observing.

Respects the observer pattern by calling clearSessionData methods on observed objects.

#### Returns:
Nothing.

#### Behavior:

- Run the `clearSessionData()` method of the `session` object.

- If `saveSlots` has been set:
  - Run the `clearSessionData()` method of each **SaveSlot** object.

- If `medals` has been set:
  - Run the `clearSessionData()` method of each **Medal** object.

- Set `medalScore` to zero.

- Set `passportIsOpen` to false.

**Notes:**
 - If new features are added to Newgrounds.io that can be affected by a session reset, you will need to implement that here.

---

### clearSession()

#### Purpose:
Signs the current user out locally. Called by [NGIO](NGIO) `endSession()` immediately after the
end-session request is sent, without waiting for the server response.

#### Returns:
Nothing.

#### Behavior:

- If the `session` object supports `clearSessionData()`, call it.
- Remove the saved session ID from persistent storage, using `sessionStorageKey`.

**Notes:**
 - Removing the stored ID is the part that makes sign-out stick. Without it the next launch
   restores the old session and silently signs the player back in — which reads as the sign-out
   button not working.
 - Test for `clearSessionData()` with a **callability check**, not a test for whether a member
   by that name exists. See [BaseObject → Testing whether a value is a model, or has an optional
   method](NewgroundsIO.BaseObject.md#testing-whether-a-value-is-a-model-or-has-an-optional-method).

---

### invalidateSession()

#### Purpose:
Discards a session the **server has rejected** — expired, invalid, or cancelled. Called by
[NGIO](NGIO) `checkSession()` when a component fails with error `104` or `111`.

> Not the same as `clearSession()` above. That one is a deliberate sign-out of a session that
> still exists; this one throws away a session that is already gone server-side, and clears the
> cached data that described it.

#### Returns:
Nothing.

#### Behavior:

- Run `onSessionCleared()` to reset the session object and all session-scoped cached data.

- Clear the `error` value on the `session` object, so a freshly started session isn't
  immediately judged by the previous session's failure.

- Remove the saved session ID from persistent storage, using `sessionStorageKey`.

**Notes:**
 - **This is stronger than a logout reset, and the difference matters.** Clearing only the
   in-memory session leaves the rejected id in storage, so the next app launch restores it and
   fails identically — the player has no way through. Clearing only storage leaves stale medals,
   save slots, and `passportIsOpen` describing a session that no longer exists.
 - After this runs, `hasSession()` is false, so the next `checkSession()` naturally starts a new
   session rather than retrying the dead one.

---

## Private Methods 
These are methods hidden from other scripts.

### markLoaded(propertyName)

#### Purpose:
Notes that the data associated with `propertyName` has been loaded from the server.

#### Parameters:
`propertyName`
- **Description**: A key matching the name of one of our state properties, for example 'medals', 'scoreBoards', 'currentVersion', etc.
- **Type**: String
- **Required**

#### Returns:
Nothing.

#### Behavior:
- Check if the `propertyName` string exists in the `dataProperties` list.
  - If it doesn't, throw an error.

- Check if the `propertyName` string exists in the `dataLoaded` list.
  - If it does, return.

- Otherwise, add `propertyName` to the `dataLoaded` list.
