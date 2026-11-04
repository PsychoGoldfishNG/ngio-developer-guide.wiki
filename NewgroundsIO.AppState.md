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

`AppState` is [Core](NewgroundsIO.Core)'s local cache of server data: medals, scoreboards,
save slots, the session, and gateway metadata. `Core` creates one in its constructor and calls
`setValueFromResult()` as responses arrive.
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper) routes result data through it, and
[NGIO](NGIO)'s `get` and `load` methods read and refresh it. It also produces
[SessionStatus](NewgroundsIO.SessionStatus) snapshots and raises
[Errors](NewgroundsIO.Errors) codes.

Build order: step 8. See [Home: Recommended Build Order](Home#recommended-build-order).
It depends on `Core`, the object factory, `Errors`, and `SessionStatus`. `Core`'s constructor
builds one of these, so the two reference each other and neither lands strictly before the other.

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

### offerGuestSaves
- **Description**: Whether a save made while nobody was signed in (a guest save) becomes the local copy of whoever signs in next. When false, guest saves stay guest-only: a signed-in player never sees them, and they're still there the next time nobody is signed in. Set through [NGIO](NGIO) `offerGuestSaves`. See **Whose local copy it is** below.
- **Type**: Boolean
- **Default Value**: true

### saveSlotCount
- **Description**: How many save slots this app has. Every app gets 3, and an app using the supporter expansion gets 10. It's only used when no slot list comes back from the gateway (nobody is signed in, or the request never got there), so the player still has empty slots to save into. Set through [NGIO](NGIO) `saveSlotCount`. See `mergeWithoutCloudList()` below.
- **Type**: Integer
- **Default Value**: 3

---

## Read-only Properties
These are properties other scripts can access but should not modify directly. They are populated from server results via `setValueFromResult()`.

> **`session` is the exception.** It really is mutable, and the library writes to it from several
> places. `Core`'s session-id setter assigns `session.id`, `clearSession()` and
> `invalidateSession()` both reset it, and a successful `App.checkSession` or `App.startSession`
> result sets `session.verified` (by way of `setValueFromResult()`). Treat the rest of the list
> as read-only, and treat `session` as shared state that several parts of the library update.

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
- **Note**: This flag only means anything once the developer using the library has both defined a version in their Newgrounds project's "Version Control" settings *and* passed that build to `core.buildVersion`. If the project has no version configured, leave `core.buildVersion` null. The server compares the two values, and sending a build version with nothing to compare it against can set this flag to `true` for a deprecation that isn't real.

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

### slotListsMerged
- **Description**: How many `CloudSave.loadSlots` results `setValueFromResult()` has merged. `loadData()` compares it before and after its request, to tell whether a slot list came back at all.
- **Type**: Integer
- **Default Value**: 0

### localSaveSlots
- **Description**: The local mirror of this app's save slots. See **Save slot local fallback** below. Nothing outside this object reaches it: the SaveSlot model goes through `readLocalSlotData()`, `writeLocalSlotData()`, and `clearLocalSlotData()` instead, which keeps the merge in one place.
- **Type**: A `LocalSaveSlotStore` instance.
- **Default Value**: A new store, scoped to this app's App ID.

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
- Create the `localSaveSlots` store, scoped by the same App ID for the same reason. See **Save slot local fallback** below.

- Using `sessionStorageKey`, check to see if a session ID has been saved.
  - If so:
    - Save it to the `id` property of our `session` model.
  - Otherwise:
    - Check if this app is hosted on the web. If so:
      - Attempt to extract the `ngio_session_id` parameter in the hosted URL's query string. If this value exists:
        - Save it to the `id` property of our `session` model.
        - **Also** save it to the `preauthenticatedId` property of the same model. You set both of them; they aren't alternatives. `isPreauthenticated()` compares the two, and that comparison is what tells apart a session handed to the app by its host page (a player already signed in on Newgrounds, who shouldn't be shown a login prompt) from one the app started for itself. Set only `id` and the app ends up prompting a player who is already logged in.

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

**Note**: `saveSlots` and `medalScore` are session-gated. If you call for them before you have a session with a user attached, the gateway refuses those components *individually*, while the request wrapped around them still succeeds. So the callback gets an `error` (code 102 when there's no session at all, code 110 with a guest session), rather than an empty result. `medals` still loads, but with no unlock status on any of them. Reporting that situation as "no saves" instead of "not signed in" is exactly the failure the three-level check in the Behavior section is there to prevent.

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

- If `propertyNames` includes `saveSlots`, note how many `CloudSave.loadSlots` results `setValueFromResult()` has merged so far (keep a private counter for it).

- Run `core.executeQueue()`. Its callback hands you a single **`NewgroundsIO.models.objects.Response`** model, or nothing at all.

  - If `propertyNames` includes `saveSlots` and that count hasn't changed, no slot list came back from the gateway: it was refused without being sent (nobody is signed in), or the request never reached the gateway. Call `mergeWithoutCloudList()`, specced below, so the local copies are still listed, along with empty slots up to `saveSlotCount`. A locally refused component and a failed request never pass through `setValueFromResult()`, so without this step a player who starts offline, or a guest, gets no slots at all.

  - Set an `error` value to null.

  - **A request can fail at three separate levels, and you have to check all three.** Check only one and a failed load gets reported as a successful empty one. Every `error` you set below is a **`NewgroundsIO.models.objects.Error`** model, which is the same type the gateway sends and the same type [`NewgroundsIO.Errors.getError()`](NewgroundsIO.Errors) returns. It's never a bare string or a one-off object. Two of its fields matter here: `code` (an integer, one of the `NewgroundsIO.Errors` constants) and `message` (a string). `getError(code)` fills both in from the code table for you.

    - **Transport**: no response object at all. Either nothing reached the gateway, or nothing came back.
      - Set the `error` value to a fresh `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE)`.

    - **Envelope**: the response has an `error` property, or its `success` is not true. The request as a whole was rejected, and no component ran.
      - Set the `error` value to the response's own `error` property, unchanged. The response parser has already cast it into an `Error` model, so pass that model straight through instead of copying its `code` and `message` into a new one. If `success` is not true but `error` is somehow missing, fall back to `getError(NewgroundsIO.Errors.INVALID_RESPONSE)`.

    - **Component**: the response succeeded, but an individual result inside it didn't. This is the ordinary shape of "you are not logged in". A request for `saveSlots` or `medalScore` without a session comes back as `{"success":true,"result":[{"component":"CloudSave.loadSlots","data":{"success":false,"error":{"code":110,...}}}]}`.
      - Set the `error` value to `firstResultError(response)`, specced below. It returns the first failed component's `error` model, or null if every component succeeded.

  - Fire the `callback` using this **AppState** instance, and the `error` value (or null if no value) as parameters.

> **Why `resultList` here, and never the scalar `result`.** `loadData` builds its request by queuing components and calling `core.executeQueue()`, which always sends the queue as an execute **list**, even when you only asked for a single property. The gateway mirrors that shape back, so the response in this callback always carries its results as `resultList`. That's an array or list, and a single entry in it is normal. The scalar `result` shape only ever comes back from `core.executeComponent()`, which `loadData` never calls.

> **Partial failure is not total failure.** The components that *did* succeed are still cached, so `hasLoaded()` will tell you which properties actually arrived. `loadData`'s callback only carries one `error`, narrowed down by `firstResultError()`, but `resultErrors()` gives you the whole set: one `{component, error}` pair per failed component, for a caller that needs to act on each of them.

---

### resultErrors(response)

#### Purpose:
Lists every component inside an otherwise-successful `response` that reported a failure of its own. One request can carry several components, so "did it work?" is really a question *per component*. A caller who's only been told that "something failed" has no way to know whether to retry, prompt for a login, or just carry on with the parts that did load.

Safe to call directly on any `NewgroundsIO.models.objects.Response`, including one returned by `core.executeComponent()`.

#### Parameters:
`response`
- **Description**: A response model, or null.
- **Type**: `NewgroundsIO.models.objects.Response` or null
- **Required**

#### Returns:
An array or list of `{component, error}` pairs. `component` is the dotted component path (e.g. `"CloudSave.loadSlots"`), and `error` is a `NewgroundsIO.models.objects.Error` model. It comes back empty when every component succeeded, **and also** when the response never got far enough to carry components at all (it's null, or its `success` is not true). Transport and envelope failures are the caller's to handle, not this method's.

#### Behavior:
- Start with an empty array or list.
- If `response` is null or its `success` is not true, return the empty array or list.
- Collect the results: use `resultList` if it's set, otherwise the scalar `result` as a one-item array or list, otherwise nothing. `loadData` always produces `resultList`, while a single-component response from `executeComponent()` uses `result`. Read whichever one is populated.
- For each result, skipping any that are null:
  - If its `success` is not true, append a `{component, error}` pair. Use the result's own `error`, or `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE)` if it reports a failure without one. Test `success`, not `error`. A refused component isn't obliged to carry an error object, so testing only `error` lets that case slip through as a success.
- Return the array or list.

---

### firstResultError(response)

#### Purpose:
Returns the first component-level failure in a `response`, or null if every component succeeded. It's a thin wrapper over `resultErrors()`, and it exists so that a `(value, error)` callback (`loadData`'s, and anything built on top of it) can keep that shape instead of having to accept an array or list.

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
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.EXPIRED`. (The server rejected this session id outright. Report `EXPIRED` here rather than a generic `ERROR`, so the caller can tell "start over" apart from "something broke")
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
      - Set the `status` value of `sessionStatus` to `NewgroundsIO.SessionStatus.SESSION_ID_PROVIDED`. (The id was supplied externally, usually by a Newgrounds.com embed, and hasn't been validated yet)
      - Return `sessionStatus`.

      > This branch has to come **before** the `passport_url` check below. A pre-authenticated
      > session doesn't have a passport URL yet, so putting it later means the app reports
      > `UNVERIFIED` and prompts an already-authenticated player to log in.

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

### isStaleSessionResult(resultObject, sentSessionId)

#### Purpose:
Tells the response import whether a result arrived for a session the app no longer holds.

A request sent just before the player signs out can come back after the sign-out, and even after a fresh session has started. A session result still describes the **old** session, and passing it to `setValueFromResult()` would put the old session back in place of the new one. A medal or save slot result describes the **old** player, and caching it would show their unlocks and saves to whoever is playing now. The response import calls this for every result, and skips `setValueFromResult()` when it returns true. See [HttpResponseHelper](NewgroundsIO.HttpResponseHelper).

#### Parameters:
`resultObject`
- **Description**: A result model extended from the **baseResult** class.
- **Type**: A `NewgroundsIO.models.baseResult` object.
- **Required**

`sentSessionId`
- **Description**: The session id the request carried, or null if it carried none.
- **Type**: String or null
- **Required**

#### Returns:
True if the result must not be cached, false otherwise.

#### Behavior:
- Treat an empty string as null, for both `sentSessionId` and the `id` value of `session`.
- If the `resultObject`'s `objectName` is "App.checkSession" or "App.startSession":
  - Return true if the `id` value of `session` doesn't match `sentSessionId`, otherwise false.
- If the `objectName` is "Medal.getList", "Medal.getMedalScore", "Medal.unlock", "CloudSave.loadSlots", "CloudSave.loadSlot", "CloudSave.setData", or "CloudSave.clearSlot":
  - Return true if `sentSessionId` is not null and doesn't match the `id` value of `session`, otherwise false.
- Otherwise return false. Every other result describes the app, not a player, and is cached as usual.

**Notes:**
 - Compare against the id the request went **out** with, not an id inside the result. That way the check never depends on what the server sends back.
 - A start is sent with no session id, so its result is only current while there's still no session. If a second start was somehow sent, its answer is stale once the first one has landed.
 - A medal or save slot request sent with **no** session describes nobody, so it stays good when a session starts while it's in flight. A medal list loaded at startup, before the first session lands, is the common case. Dropping it would leave the game with no medals at all.
 - The result is still returned to whoever made the call. Only the cache write is skipped.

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
  - If `resultObject` has no `session` value, stop here. A rejected check or start call still
    reaches this method, just with no `session` payload, and the existing cached session (if
    there is one) has to be left exactly as it was. Falling through without this guard either
    throws, because there's nothing to update on a first check, or wrongly marks a stale,
    untouched session as `verified` based on old state.
  - If the `session` property hasn't been set yet:
    - Set `session` to the `resultObject`'s `session` property.
    - **Do not call `markLoaded('session')`.** `'session'` isn't in `dataProperties`, and `markLoaded` throws on any name outside that list. Session readiness is tracked by the session model's own `verified` flag, not by the loaded-data list.
  - Otherwise:
    - Use `session`'s `importFromObject()` method with `resultObject`'s `session` property.
  - If the session is not expired and has no error:
    - Set `session`'s `verified` property to true.
    
- If the name is "App.getCurrentVersion":
  - Set the `currentVersion` property to `resultObject`'s `current_version` value.
  - Set the `clientDeprecated` property to `resultObject`'s `client_deprecated` value.
  - Call `markLoaded('currentVersion')` only. **Not `markLoaded('clientDeprecated')`**, which isn't in `dataProperties` and would throw. Both values arrive from the same component anyway, so `currentVersion` being loaded already tells you `clientDeprecated` is too.

- If the name is "App.getHostLicense":
  - Set the `hostApproved` property to `resultObject`'s `host_approved` value.
  - Call `markLoaded('hostApproved')`.

> **Results that describe another app's data have to be rejected outright.** Four components
> accept an `app_id` parameter, which lets an approved app read a *different* app's data:
> `Medal.getList`, `ScoreBoard.getScores`, `CloudSave.loadSlot`, and `CloudSave.loadSlots`.
> Their results echo that id back in an `app_id` property, and leave it empty for ordinary
> local calls. The server identifies foreign data for you, so you don't need to correlate
> requests with responses to figure it out.
>
> Check for that before applying any branch below. This object models **one** app: the one
> the client is running as. Caching a foreign medal list would replace the local list
> wholesale and mark it loaded, so `getMedals()` would hand the game somebody else's medals
> as its own. The same goes for save slots, where the corruption is silent and sticks around
> for the rest of the session.
>
> The caller still receives the foreign result normally. It's only barred from these caches.
> The session bookkeeping at the end runs either way, since that's about who is signed in
> rather than which app the payload described.

> **A failed component still arrives here.** When a call fails, the server returns a result
> model that carries an error and *no payload*. A rejected `Medal.unlock` has no `medal`, and
> a rejected `Medal.getList` has no `medals`. So every branch below has to check its payload
> before caching or merging it.
>
> Skip that check and you get a null dereference on any rejected medal unlock. If that
> exception escapes `setValueFromResult()`, everything after it gets skipped too, including
> the session bookkeeping at the end, and, in a batched request, every remaining result. The
> developer then sees a generic "invalid response from server" instead of the real message
> the gateway actually sent.

> **The three list results are complete snapshots, merged by `id` in place.**
> `CloudSave.loadSlots`, `Medal.getList`, and `ScoreBoard.getBoards` each return the app's
> *entire* set of that thing on every call: same `id`s, same count, every time. An empty save
> slot is still in the list as a `SaveSlot` with a null `url`, rather than being left out. So
> "the lookup loaded two slots with data" means two entries in the full list came back with a
> non-null `url`, not that the response only held two entries.
>
> That means on a refresh (the **Otherwise** branches below) every incoming entry matches a
> cached one by `id`, and the match loop covers the whole list with nothing left over. Apply
> each match with `importFromObject()`, which **overwrites every field**. A slot filled or
> cleared on another device, a newly unlocked medal, changed board metadata: all of it lands,
> and no stale value survives. Updating the cached objects in place, rather than swapping out
> the array or list, keeps any reference the game is already holding pointed at live data...
> whatever `getSaveSlot(2)` handed back, a medal bound to a HUD, and so on.
>
> An `id` that shows up on one side but not the other is outside what this loop handles. That
> only happens when the set itself changes mid-session, like the app's save-slot count being
> changed or a new medal being added, and that calls for re-initializing.

- If the name is "CloudSave.loadSlots":
  - Add one to `slotListsMerged`, so `loadData()` can tell a slot list came back.
  - Call `applySlotList()` with `resultObject`'s `slots`. A missing `slots` value means the
    gateway refused the call, which is the offline or signed-out case the fallback exists for, so
    it's merged like any other rather than dropped. `applySlotList()` does the following:
  - Reconcile the slots against the local mirror, as described in **Save slot local fallback**
    below. That step produces the slot list and sets each slot's `source`.
  - If reconciling produced no slots at all, stop here. Nothing arrived from either copy, so
    caching nothing and marking the property loaded anyway would have `hasLoaded('saveSlots')`
    answering true for data that never came.
  - If the `saveSlots` property hasn't been set yet:
    - Set the `saveSlots` property to the reconciled list.
    - Call `markLoaded('saveSlots')`.

  - Otherwise (see the snapshot note above):
    - For every reconciled slot, find the cached **SaveSlot** with the same `id` and update it
      with `importFromObject()`. Do not replace the `saveSlots` array or list.
    - Add any reconciled slot whose `id` the cache has never seen, then sort the list by `id`.
      A first listing made while offline holds only the ids that exist locally, so the cloud's
      ids arrive later and must not be dropped.
    - Copy each reconciled slot's `source` onto its cached slot. `source` is not a schema
      property, so `importFromObject()` does not carry it across, and without this step the
      cached slot keeps a badge from the previous listing.

- If the name is "CloudSave.loadSlot", "CloudSave.setData" **or** "CloudSave.clearSlot":

  - Do the following only if the `saveSlots` property has been set (we expect people to load the slot list before saving to it) **and `resultObject` has a `slot` value**:
    - Find the **SaveSlot** that has the same `id` as the `slot` in `resultObject` and use `importFromObject()` to update it with the new values.

  > All three components return the same `slot` payload, and all three are handled the same
  > way. Leave one out and you end up with stale slot metadata (size, timestamp, url) sitting
  > in the cache.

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

  - **If `resultObject` has no `medal` value, stop here.** The unlock was rejected, either
    for an unknown medal id or for having no session. Reading `medal.id` at that point is
    the null dereference described above, and `medal_score` will still be sitting at its
    `0` default, so applying it would wipe out the cached total.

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

    > The chain matters here. The first condition is true exactly when there's no
    > `session` object to look at, so testing the other two independently means reading
    > properties off of null. That's precisely what happens when a login gets cancelled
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

- Run `onSessionCleared()` to reset the session object and all session-scoped cached data.
- Clear the `error` value on the `session` object, so a freshly started session isn't
  immediately judged by the previous session's failure.
- Remove the saved session ID from persistent storage, using `sessionStorageKey`.

**Notes:**
 - Removing the stored ID is the part that makes a sign-out stick. Without it, the next launch
   restores the old session and silently signs the player back in, which to them looks like the
   sign-out button is broken.
 - Resetting everything else is what makes the device safe to hand to someone else. Clear only the
   session and the next player sees the last one's medal unlocks and save slots, and if they
   signed out while Passport was open, `passportIsOpen` stays true and `openPassport()` refuses
   to open it again.
 - If your `session`, medal, or save slot models make `clearSessionData()` optional, test for it
   with a **callability check**, not by testing whether a member of that name exists. See
   [BaseObject: Testing whether a value is a model, or has an optional
   method](NewgroundsIO.BaseObject#testing-whether-a-value-is-a-model-or-has-an-optional-method).

---

### invalidateSession()

#### Purpose:
Discards a session the **server has rejected**, whether it's expired, invalid, or cancelled.
Called by [NGIO](NGIO) `checkSession()` when a component fails with error `104` or `111`.

> It does the same reset as `clearSession()` above, but for a different reason. That one is a
> deliberate sign-out of a session that still exists. This one throws away a session that's
> already gone on the server side. Keeping both names makes each call site say why it's
> resetting.

#### Returns:
Nothing.

#### Behavior:

- Run `clearSession()`.

**Notes:**
 - **Both halves of the reset matter here.** Clear only the in-memory session and the rejected id
   stays in storage, so the next app launch restores it and fails in exactly the same way,
   leaving the player stuck with no way through. Clear only storage and you're left with stale
   medals, save slots, and a `passportIsOpen` flag all describing a session that no longer exists.
 - Once this has run, `hasSession()` is false, so the next `checkSession()` starts a new session
   on its own rather than retrying the dead one.

---

## Save slot local fallback

A save slot is intended to be stored on the cloud, with a local fallback protecting it from
network loss and server outages. The cloud copy is the primary one, the local copy is a safety
net, and each slot's `source` property says which of the two you are currently looking at.

This object already caches save slots and already merges incoming ones by `id`, so deciding
which of two copies wins is that same job with one more source. It belongs here rather than in
a UI component: build it into a component and two components each keep their own cache and can
disagree, while a game that uses the library without those components gets no resilience at all.

**There is no setting to turn this on or off.** Choosing the newer of two copies is safe on its
own, and a flag would mean most games never get the protection, which is the whole point of
having it in the library.

### Whose local copy it is

On a shared machine (a family PC, a school lab, an expo kiosk) several players use the same
storage, so a local copy has to belong to someone. It belongs to whoever wrote it: the signed-in
user, or a guest when nobody is signed in. Every read and write goes through the current owner,
from `getLocalSlotOwner()`, so one player's local copy never reaches another. A player who signs
out and comes back later finds their own local copies right where they left them.

Guest copies are the one exception, and only when `offerGuestSaves` is true. When a player signs
in, each guest copy is offered to them once, by `adoptGuestSaves()`. It becomes the player's own
local copy if it's newer than the one they already have, and it's removed from the guest copies
either way, so the player after them never gets it too. With `offerGuestSaves` off, guest copies
are left alone and only show up while nobody is signed in.

### LocalSaveSlotStore

The store owns the local copy and nothing else: keys, App ID and owner scoping, the registry and
payload split, serialization, corrupt data handling, and datetime stamping. It knows nothing about
the cloud, about merging, or about which copy is newer. It is private to this object, which is its
only caller.

Every store method takes an `owner`: the user id the copy belongs to, or null for a guest.

Mirror the cloud API's **data** shape, not its transport. The store reads and writes slot data
synchronously and returns plain slot data rather than model instances: building models goes
through the object factory and needs `core`, which is this object's job, not the store's. Do not
give it fake response envelopes or callbacks to make it look more like a gateway call than it is.
The parallel breaks down in exactly one place, and it is worth knowing about: a cloud slot has a
`url` to fetch from, and a local-only slot has none, because there is nothing to fetch. A store
that invented one would send `loadDataRaw()` after a file that does not exist.

Storage rules, all of them load-bearing:

- **Keep the registry and the payloads under separate keys**, one payload key per slot. This
  mirrors the gateway's own split between `CloudSave.loadSlots`, which returns metadata for every
  slot, and `CloudSave.loadSlot`, which returns one slot's data. It means writing one slot's
  payload never rewrites every other slot's metadata.
- **Scope every key by App ID**, exactly as `sessionStorageKey` does, and for the identical
  reason: apps on the same host share a storage space, so an unqualified key collides across
  every game using the library there.
- **Scope every key by owner too.** A player's keys add `:user:` and their user id after the App
  ID, for example `ngio-local-save-slots-for-{appId}:user:{userId}:slot:{id}`. Guest keys leave
  it out (`ngio-local-save-slots-for-{appId}:slot:{id}`). Separate keys, rather than an owner
  field on one shared entry, mean one player's save never overwrites another's local copy of the
  same slot.
- **Write the payload before the registry.** If the payload write fails, usually on quota, the
  registry is not left claiming a slot holds data that was never stored.
- **Treat unparseable stored data as absent, not fatal.** Return an empty registry and carry on
  against the cloud.
- **Report a failed write, do not throw.** Quota limits, private browsing, and storage disabled
  by the user are all real, and a failed local write is a leg the caller weighs against the cloud
  leg rather than an error.
- **Stamp each entry with a `datetime`**, defaulting to now. A fresh save wants that; a
  write-through cache of a cloud load passes the cloud's own datetime instead, so caching a slot
  never makes the local copy look newer than the copy it came from.

### The merge

Run this whenever a `CloudSave.loadSlots` result arrives:

- **Work out the owner first.** Get it from `getLocalSlotOwner()`. If a player is signed in and
  `offerGuestSaves` is true, call `adoptGuestSaves()` with their id. Then read only that owner's
  local copies.
- **Build the list across the full slot id range**, meaning every id the cloud returned plus
  every id present locally, sorted by id. A slot saved while offline exists locally and nowhere
  else, and still belongs in the list.
- **Compare the two copies by their ISO 8601 `datetime`, and take the newer one.** The cloud
  wins ties, since a save that round-tripped is the more complete state, and it wins an
  unparseable local datetime too.
- **A newer local copy only wins outright when the cloud slot is empty or missing.** When the
  cloud holds a save too, either choice loses one of them, so don't pick. Keep the cloud slot and
  mark it as a conflict. See **Conflicts** below.
- **Record the decision on the slot's `source`,** as `"cloud"`, `"local"`, or `"conflict"`.
- **Have loading consult that record** rather than working freshness out again for itself. This
  is the most valuable detail here. If the two calculations ever disagree, a row shows a cloud
  badge while loading quietly reads the local copy. Since `source` is the same property the UI
  reads for its badge, there is only one answer and the two cannot drift apart.

### Reading and writing

- **Sync is passive.** Never push a fresher local copy to the cloud on its own. It gets there on
  the player's next explicit save, or when the game resolves a conflict with `keepLocal()`, and
  nowhere else.
- **Dual-write on save and on clear**, local first and then the cloud. If the cloud leg fails
  while the local leg succeeded, that is still a success, reported with `source` set to
  `"local"`. Fail only when both legs fail. A player must never be told a save they still have
  was lost.
- **Once the cloud accepts a save, re-stamp the local copy with the cloud's datetime.** The local
  copy was stamped with the device's clock, and if that runs ahead of the server's, a copy that
  matches the cloud exactly would look newer and be reported as a conflict on the next load.
- **Write through to the local copy on a cloud load,** so the same data is there next time the
  cloud is not.
- **Remember the owner across anything asynchronous.** A cloud load or write that finishes after
  the player changed must not write to, or read from, the next owner's local copies.

These are carried out by the SaveSlot model's own methods. See
[Model-Generation](Model-Generation), SaveSlot Model.

### Conflicts

A slot is in conflict when both copies hold a save and the local one is newer. That's usually a
save made while the player was offline, after an earlier save had already reached the cloud.
Either choice loses one of the two saves, so the library never decides this for the player, and
it never shows UI of its own. It reports the conflict, and the game asks.

- **A conflicted slot's own fields describe the cloud copy.** Its `source` is `"conflict"`, and
  `getLocalCopy()` gives the local copy's size and datetime, so a game can show the player both.
- **Loading a conflicted slot returns the local copy**, the same as it did before conflicts
  existed, so a game that never checks for them keeps working.
- **The game resolves it with `keepLocal()` or `keepCloud()`.** `keepLocal()` saves the local copy
  to the cloud, replacing the cloud copy. `keepCloud()` drops the local copy and sends nothing.
  Tell the player that keeping the local copy replaces the one in the cloud.

### getLocalSlotOwner()

#### Purpose:
Says who local slot copies currently belong to.

#### Returns:
The signed-in user's id, or null for a guest.

#### Behavior:
- If `session` has a `user`, return that user's `id`.
- Otherwise, return null.

### readLocalSlotData(id)

#### Purpose:
Reads the current owner's local copy of one slot. Used by SaveSlot `loadDataRaw()` and
`keepLocal()`.

#### Parameters:
`id`
- **Description**: The slot number.
- **Type**: Number
- **Required**

#### Returns:
The stored data as a string, or null if this slot has no local copy.

#### Behavior:
- Return the store's payload for `id`, for the owner from `getLocalSlotOwner()`.

### getLocalSlotEntry(id)

#### Purpose:
Describes the current owner's local copy of one slot. Used by SaveSlot `getLocalCopy()`.

#### Parameters:
`id`
- **Description**: The slot number.
- **Type**: Number
- **Required**

#### Returns:
An object with the copy's `size` and `datetime`, or null if there is no local copy.

#### Behavior:
- Look up `id` in the store's registry for the owner from `getLocalSlotOwner()`.
- If there's no entry, return null.
- Otherwise, return its `size` and `datetime`.

### writeLocalSlotData(id, data, datetime)

#### Purpose:
Mirrors one slot's save data locally, for the current owner. Used for the local leg of a dual
write, for the write-through cache after a cloud load, and to re-stamp a save the cloud accepted.

#### Parameters:
`id`
- **Description**: The slot number.
- **Type**: Number
- **Required**

`data`
- **Description**: The raw save data to store.
- **Type**: String
- **Required**

`datetime`
- **Description**: The ISO 8601 datetime to stamp this copy with. Defaults to now. Pass the cloud's own datetime when caching a cloud load.
- **Type**: String
- **Optional**

#### Returns:
True if the write landed, false if it did not.

#### Behavior:
- Write the entry through the store, for the owner from `getLocalSlotOwner()`, and return whether
  it succeeded.

### clearLocalSlotData(id)

#### Purpose:
Drops the current owner's local copy of one slot. Used by SaveSlot `clearData()` and
`keepCloud()`.

#### Parameters:
`id`
- **Description**: The slot number.
- **Type**: Number
- **Required**

#### Returns:
True if the local copy was dropped, false if the write failed.

#### Behavior:
- Delete the entry through the store, for the owner from `getLocalSlotOwner()`, and return
  whether it succeeded.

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

### mergeWithoutCloudList()

#### Purpose:
Runs the save slot merge for a `loadData()` that got no slot list back from the gateway. See
**Save slot local fallback** above.

#### Returns:
Nothing.

#### Behavior:
- If `saveSlots` is null, run the merge with no cloud slots at all, so the result is the current
  owner's local copies.
- Otherwise, run the merge with the cached slots standing in for the cloud's list, leaving out any
  whose `source` is `"local"`.
- Then, for every id from 1 to `saveSlotCount` that `saveSlots` has no slot for, add an empty one:
  a SaveSlot built through the object factory with that `id`, a `size` of 0, a null `datetime`
  and `url`, a `timestamp` of 0, and `source` set to `"local"`. Keep `saveSlots` sorted by id. If
  `saveSlots` was null, the added slots become the list, and `saveSlots` is marked loaded.

> **Why the cached slots, and not nothing.** They're the last thing known about the cloud copies.
> Merging against no cloud list at all would let a local copy win every slot, so an older local
> copy would replace a newer cloud copy just because the network dropped. A cached slot describing
> a local copy says nothing about the cloud, which is why those are left out. After a sign-out
> every cached slot has been emptied by `clearSessionData()`, so the new owner's local copies are
> simply listed.

> **Why the empty slots.** The gateway only lists slots for a signed-in player who can reach it.
> Without them, a guest, or a player who starts offline, has only the slots this device already
> holds a copy of, and nowhere to make a first save. An empty slot describes the empty local copy,
> since nothing is known about the cloud's, and a save into it lands locally like any other. When
> a slot list does come back, it's merged into these same slots by id.

### adoptGuestSaves(owner)

#### Purpose:
Offers each guest copy to the player who just signed in, once. See **Whose local copy it is**
above.

#### Parameters:
`owner`
- **Description**: The signed-in user's id.
- **Type**: Number
- **Required**

#### Returns:
Nothing.

#### Behavior:
- For each entry in the store's guest registry (owner null):
  - Read the guest payload for that slot.
  - If there is one, compare the guest entry's `datetime` with the player's own entry for the
    same slot. If the player has no entry, or the guest one is newer, write the guest payload into
    the player's copies, keeping the guest entry's `datetime`.
    - If that write fails, leave the guest copy where it is and move on, rather than losing it.
  - Delete the guest entry.
