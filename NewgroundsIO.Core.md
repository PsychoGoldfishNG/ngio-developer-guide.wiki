# Core

## Namespace:
`NewgroundsIO`

## Overview

The **Core** object exists to:
- Handle communication to and from the server.
- Encrypt secure components.
- Store local representations of server-side data, in predictable models, for instant access.
- Apply real-time updates to local objects and values representing data on the server.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **Models an Application** - This object represents a single, client-side application.
- **Persistence** - This object houses persistent values and objects representing server-side data.
- **Provide a Network Interface** - This object provides an interface for sending components to the server and processing their results.

---

## Constants
These are set once and never change.

### GATEWAY_URL
- **Description**: The HTTPS endpoint all **Newgrounds.io** calls are sent to.
- **Type**: String
- **Value**: https://www.newgrounds.io/gateway_v3.php

### LIBRARY_VERSION
- **Description**: The version of *this library*, not of the app or the gateway.
- **Type**: String
- **Notes**: Bump it when you release a change. It is worth logging at init alongside the app id and build version — when someone reports a bug against "the Newgrounds.io library", this is what identifies which one and which revision they actually have.

### MAX_QUEUE_SIZE
- **Description**: The maximum number of components that can be executed in a single request.
- **Type**: Number
- **Value**: 10

---

## Read-only Properties
These are properties other scripts can access but not modify.

### appId
- **Description**: The App ID provided in a Newgrounds Project's API Tools page.
- **Type**: String

### buildVersion
- **Description**: The version number of the app at build time. Should use XX.XX.XXXX style version number formatting.
- **Type**: String
- **Default Value**: null

### appState
- **Description**: An object containing the state of application data loaded from the server.
- **Type**: `NewgroundsIO.AppState`
- **Default Value**: null

## Private Properties 
These are properties only used internally by this object.

### encryptionKey
- **Description**: The encryption key provided in a Newgrounds Project's API Tools page.
- **Type**: String or Binary (depends on encryption implementation)
- **Notes**: If your platform/language cannot support encryption, this property is not needed.

### componentQueue
- **Description**: An array/list used to queue components that will be executed on the server in a single request.
- **Type**: Array/List
- **Default Value**: An empty Array or List

---

## Public Properties
These properties can be read and modified by other scripts.

### useDebugMode
- **Description**: Informs the core whether or not to operate in debug mode. In debug mode, component calls will return expected results, but will not actually record anything on the server. Useful for testing features like medal unlocks, without actually unlocking them on your account.
- **Type**: Boolean
- **Default Value**: false

### debugNetworkCalls
- **Description**: When true, log every request sent and every response received.
- **Type**: Boolean
- **Default Value**: false
- **Notes**: Separate from `useDebugMode`, and the two are easy to confuse. This one only affects *logging* and changes nothing about what the server does; `useDebugMode` changes server behaviour, so calls execute but do not save. You can want either without the other, which is why they are two flags.

### networkObserver
- **Description**: An optional callback that receives raw gateway traffic, called as `networkObserver(direction, detail)`.
- **Type**: Function, or null
- **Default Value**: null
- **Notes**: `debugNetworkCalls` can only write to a console, which is fine while you are watching one and useless otherwise. An observer hands you the same packets as data, so you can attach them to a bug report, show them in a debug overlay, or hold them against a failing test. The two settings are independent — set either, both or neither.

  `direction` is one of `"request"`, `"response"` or `"error"`. `detail` is the raw payload, or a description of the error.

  Exceptions thrown by an observer are swallowed. It runs inside the transport callbacks, so letting it throw would abort a request or response mid-flight — a logging mistake must not break the call it was logging.

---

## Session Access

### hasSession()

#### Purpose:
Reports whether there is a usable session, without contacting the server.

#### Returns:
Boolean.

#### Behavior:
- Return true only if `appState`, `appState.session` and `appState.session.id` all exist and the id is not empty
- Otherwise return false

#### Notes:
- A session object exists from construction onward but starts with a null id, so **"session is not null" does not mean "we have a session"** — the id check is the one that matters.
- This is what `ScoreBoard.getScores()` consults before applying a `social` filter, and what component validation uses for `requiresSession`.

---

### sessionId

A read/write accessor for the current session ID, provided as a convenience over reaching through `appState.session.id`.

**Reading**: return `appState.session.id`, or null if there is no app state or no session.

**Writing**: assign to `appState.session.id`. If no session object exists yet, build one through the object factory first, then assign — so setting an ID on a fresh Core works rather than failing silently.

Used when restoring a session from persistent storage or from a launch parameter.

---

## Constructor(appId, encryptionKey, buildVersion, useDebugMode)

#### Parameters:
`appId`
- **Description**: The App ID provided in a Newgrounds Project's API Tools page.
- **Type**: String
- **Required**

`encryptionKey`
- **Description**: The encryption key provided in a Newgrounds Project's API Tools page.
- **Type**: String
- **Required**
- **Notes**: If your platform/language cannot support encryption, this parameter is not needed.

`buildVersion`
- **Description**: The version number of the app at build time. Should use XX.XX.XXXX style version number formatting.
- **Type**: String
- **Optional**  
- **Default Value**: null

`useDebugMode`
- **Description**: Informs the core whether or not to operate in debug mode.
- **Type**: Boolean
- **Optional**  
- **Default Value**: false

#### Behavior:
- Save the values of `appId`, `encryptionKey`, `buildVersion` and `useDebugMode`.

- Set `appState` to a new `NewgroundsIO.AppState` instance using this **Core** instance.

**Note**: If your encryption implementation uses binary keys, convert the `encryptionKey` string to binary (using Base64 or Hex decoding) before saving it.

---

## Public API 
These are methods other scripts can access.

### queueComponent(componentModel)

#### Purpose:
Adds component objects to a queue where they can all eventually be executed in a single request. Used for bulk-loading data and limiting unnecessary server requests.

#### Parameters:
`componentModel`
- **Description**: A component model instance with all the required properties already set.
- **Type**: Any `NewgroundsIO.models.baseComponent` model.
- **Required**

#### Returns:
Nothing.

#### Behavior:
- Check if `componentQueue` has fewer than `MAX_QUEUE_SIZE` items:
  - If no: Throw an error: "Component queue limit exceeded"
  - If yes:
    - Build an `Execute` wrapper through the object factory
    - Set its `core` to this Core instance
    - Call `setComponent(componentModel)` on it
    - Add **the wrapper**, not the bare component, to `componentQueue`

**Queue the wrapper, not the component.** Wrapping at queue time rather than at send time means the queue holds one uniform type, and `executeQueue()` becomes a straight batch-and-send instead of a loop that has to build things. It also fixes the identity of each entry at the moment it was queued, which is what makes ordering predictable when components are queued from several places.

This does **not** mean the parameters are frozen — `setComponent()` records the component and reads it again at send time, which is why encryption happens during serialization rather than here. See [Model Generation](Model-Generation.md#special-methods).

---

### executeQueue(callback, thisArg)

#### Purpose:
Passes one or more components to the server for execution and sends back the results.

#### Parameters:
`callback`
- **Signature**: `callback(responseModel)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home.md#asynchronous-design-callbacks-promises-and-binding).
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- If `componentQueue` is empty:
  - Call `callback` with **null**
  - Return

- **Partition first.** Walk `componentQueue` once and sort each entry into one of two lists, without modifying the queue:
  - Entries whose wrapped component has `redirect` set to true → the redirect list
  - Everything else → `toExecute`

- **Clear `componentQueue`** now that the walk is finished, so nothing can execute twice.

- Send each entry in the redirect list on its own, via `executeComponent()`. Redirects navigate the browser rather than exchanging JSON, so they cannot be batched with anything.

- If `toExecute` is empty:
  - Call `callback` with **null**
  - Return

- Call `sendRequest(toExecute, false, callback)` to send the remaining components in one request

> **Do not clear the queue from inside the loop.** Modifying a list while iterating it is
> undefined-to-unpleasant in most languages, and it is reachable here — a redirect anywhere but
> the last position triggers it. Partition, then clear, then act.

> **The empty-queue callback value is `null`, not an empty array.** Callers receive a Response
> model on the normal path, and handing back an array on one branch means every caller has to
> test the type before using it. Null reads as "no response", which is what happened.

---

### executeComponent(componentModel, callback, thisArg)

#### Purpose:
Executes a single component on the server and sends back the results.

#### Parameters: 
`componentModel`
- **Description**: A component model instance with all the required properties already set.
- **Type**: Any `NewgroundsIO.models.baseComponent` model.
- **Required**

`callback`
- **Signature**: `callback(result)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home.md#asynchronous-design-callbacks-promises-and-binding).
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- If `componentModel` has no `core` set, set it to this Core instance
- Create new `NewgroundsIO.models.objects.Execute` called `executeModel`
- Set `executeModel.core` to this Core instance
- Call `executeModel.setComponent(componentModel)` to wrap the component for the server
- Call `sendRequest(executeModel, componentModel.redirect, callback)`

> **The callback receives a `Response`, not a result.** Reach the result through
> `response.getResult()` (or `getResultList()` for a queue). This trips people up because the
> parameter is often named `result`; a component callback that treats its argument as a result
> model will read undefined properties on every call.

---

### callComponent(componentPath, componentParams, callback, thisArg, callbackParams)

#### Purpose:
Convenience wrapper for the common "build one component, set some properties, run it" flow. It
takes a component path as a **string** rather than requiring the caller to know the model class,
which is what lets object models call the API without importing their own component classes.

Every wrapper method on the object models — `Medal.unlock()`, `ScoreBoard.getScores()`,
`ScoreBoard.postScore()`, `SaveSlot.setData()`, `SaveSlot.clear()` — routes through this.

#### Parameters:
`componentPath`
- **Description**: The component to run, as `"Scope.method"` — e.g. `"Medal.unlock"`.
- **Type**: String
- **Required**

`componentParams`
- **Description**: Property values to apply to the component before executing, e.g. `{id: 5}`.
- **Type**: Object/Map, or null
- **Optional**
- **Default Value**: null

`callback`
- **Signature**: `callback(response, callbackParams)`
- **Type**: Function
- **Optional**
- **Default Value**: null

`thisArg`
- **Description**: The context/scope to invoke `callback` in. Required in languages where a
  detached function loses its owner; see the note on binding below.
- **Optional**
- **Default Value**: null

`callbackParams`
- **Description**: Arbitrary caller data passed straight through to `callback` as its second
  argument. This is how a wrapper method smuggles the *developer's* callback and scope through
  to its own internal handler.
- **Type**: Object/Map, or null
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- Split `componentPath` on `.` — it must produce exactly two parts.
  - If it does not, report an invalid-path error through the error path below and return.
- Create the component via the object factory, using the two parts as component name and method.
  - If the factory returns nothing, treat it as a "component not found" error and return.
- If `componentParams` is set, apply it to the component:
  - Prefer the component's own `importFromObject()` if it has one.
  - Otherwise copy each key onto the component, skipping keys the component doesn't declare.
- Wrap `callback` so that it is invoked with `thisArg` as its scope, receiving
  `(response, callbackParams)`.
- Call `executeComponent(component, wrappedCallback)`.

#### Error handling:
Failures here are *local* — a malformed path or an unknown component — so there is no server
response to hand back. Invoke `callback` with an object carrying `success: false` and an `error`
describing the problem.

> ⚠️ **Note the shape difference.** On success the callback's first argument is a `Response`
> model; on these local failures it is a plain object whose `error` is a **string**, not an
> `Error` model. A caller that unconditionally calls `response.getResult()` will break on the
> failure path. Guard for it, and prefer failing loudly during development — both conditions
> mean a hardcoded component path is wrong, which is a programming error rather than something
> a player can cause.

#### Why `thisArg` and `callbackParams` both exist:

They solve different halves of the same problem. `thisArg` restores the *scope* an internal
handler needs; `callbackParams` carries the *developer's* callback and scope through to it. A
wrapper method uses both at once:

```
// Medal.unlock(callback, thisArg) - the developer's callback and scope get boxed up...
callbackParams = { callback: callback, thisArg: thisArg }

// ...and travel through callComponent to the model's own private handler, which runs
// with the Medal as its scope and unboxes them to notify the developer.
core.callComponent("Medal.unlock", { id: this.id }, this.onUnlock, this, callbackParams)
```

Without `thisArg`, `onUnlock` could not touch the medal it belongs to. Without
`callbackParams`, it would have nothing to call when it finished. Every shipped `.fla` component
depends on this pattern working.

---

### encryptData(text)

#### Purpose:
Encrypts a text value (presumably a JSON string) into an encoded string to obfuscate secure components. Intended to make cheating harder.

This method is public so that Execute models can use it when handling secure components, and to facilitate testing encryption functionality.

> **If your platform's crypto API is asynchronous, that is fine.** Some platforms only
> offer async encryption — a browser's `crypto.subtle` is the common case. These methods
> may return a promise/future on such a platform, and `sendRequest()` awaits it.
>
> This works because **encryption only ever happens inside a network call, which is
> already asynchronous.** Secure components are not encrypted when they are built or
> queued — `setComponent()` records the component and its parameters, and encryption
> happens later, during request serialization, on the send path. Nothing synchronous is
> waiting on the result.
>
> That timing rule exists for a different reason (see
> [Model Generation](Model-Generation.md#encryption-happens-at-send-time-not-at-queue-time)
> — encrypting at queue time freezes parameters and ships stale data). Keeping to it also
> means an async cipher costs you nothing. Prefer your platform's native crypto over
> bundling a synchronous implementation to avoid the await.

#### Parameters:
`text`
- **Description**: The text to encrypt (presumably a JSON string).
- **Type**: String
- **Required**

#### Returns:
String - The encrypted/encoded data.

#### Behavior:
- Encrypt `text` using your encryption cipher (AES-128 or RC4) with the `encryptionKey`
- If the result is binary data:
  - Encode it to a string using Base64 or Hexadecimal encoding
- Return the encrypted/encoded string

#### The exact byte layout

Every one of these choices produces a payload the server rejects with error `201`
(`INVALID_ENCRYPTION`) if you get it wrong — and `201` is also what a wrong key produces, so
the failures are indistinguishable. Get them from here rather than guessing.

**The key is Base64.** Decode `encryptionKey` to bytes before use. For AES-128 that yields
exactly **16 bytes** — `qsqKxz5dJouIkUNe3NBppQ==` decodes to 16, which is the giveaway.
Using the ASCII bytes of the key *string* is the obvious wrong turn and fails with `201`.

**AES-128-CBC:**

1. Generate a **random 16-byte IV** for every call. Do not reuse one, and do not use a fixed IV.
2. Encrypt the UTF-8 bytes of `text` with AES-128 in **CBC** mode, **PKCS#7** padding.
3. Concatenate **IV bytes first, then ciphertext bytes**.
4. Base64-encode that concatenation **as one unit**. Do not encode the two halves separately.

Decryption is the mirror: Base64-decode, take the first 16 bytes as the IV, the rest as
ciphertext.

**RC4:** Base64-decode the key the same way, encrypt the plaintext bytes, Base64-encode the
result. There is no IV and no padding.

#### Test vectors

These let you verify your cipher **offline**, which is otherwise impossible — the only other
oracle is the live gateway answering yes or no.

**AES-128-CBC.** This exact payload was sent to the gateway and accepted (it unlocked medal
`88364` and returned `success: true`), so it is the format the server accepts rather than
merely the format one library produces.

| | |
|---|---|
| Key (Base64) | `1FjdwbrBGZ4oBZuMPhXqBQ==` |
| Key (hex, 16 bytes) | `d458ddc1bac1199e28059b8c3e15ea05` |
| Plaintext (54 bytes, UTF-8) | `{"component":"Medal.unlock","parameters":{"id":88364}}` |
| IV (hex, 16 bytes) | `908b6c7531ffa5459219175b27ed32fe` |
| Padding | PKCS#7, 10 bytes of `0x0a` |
| **Output (Base64)** | `kItsdTH/pUWSGRdbJ+0y/v9hKfd3JYAUoiye4QP/oOdMuCUyRwJ/NLpPCyP21nVhMSV74ZbV8aNT47BkzAxgJ+Mw3dGhy3TFYi8MnDYE6xo=` |

Two tests to write from it:

- **Decrypt** (the important one): key + output → must produce exactly that plaintext. This
  single assertion exercises key decoding, IV extraction, CBC mode, PKCS#7 padding and Base64
  in one go. It needs no IV control, so it works against any implementation.
- **Encrypt with a pinned IV**: feeding the IV above must reproduce the output **byte for
  byte**. Only possible if your cipher lets you inject an IV; if it doesn't, a round-trip test
  (encrypt with a random IV, decrypt your own output) is the fallback.

**RC4.** Same provenance — sent to the gateway and accepted, unlocking medal `83010`.

| | |
|---|---|
| Key (Base64) | `UtKQ/4YaJ9qxl/0k1qPjMQ==` |
| Key (hex, 16 bytes) | `52d290ff861a27dab197fd24d6a3e331` |
| Plaintext (54 bytes, UTF-8) | `{"component":"Medal.unlock","parameters":{"id":83010}}` |
| **Output (Base64)** | `tMy4enlweAljLzb8Aiab3ErWHjz2gLpMSjEJIzf6oFigx+TkV3sXabO2p5g3Rtf9TseZRcXo` |

RC4 is symmetric, so one test covers both directions: encrypting the plaintext must reproduce
the output exactly, and decrypting the output must reproduce the plaintext. Note the
ciphertext is **54 bytes — identical to the plaintext length**, which is the quickest way to
confirm you have added neither an IV nor padding.

> **The plaintext is the execute object**, not the whole request: `component` and `parameters`
> only. No `echo`, no `session_id`, no `app_id` — those stay outside, on the request. The
> encrypted string is then wrapped as `{"secure": "<output>"}` in place of the execute object.

> **Non-ASCII: encrypt UTF-8 bytes, not UTF-16 code units.** Medal unlocks are pure ASCII so
> this never comes up there, but `CloudSave.setData` payloads and scoreboard tags carry user
> text. A language whose "characters" are UTF-16 code units will silently produce one byte
> where UTF-8 needs two — `é` (U+00E9) is the cheapest case to test. Encode the string to
> UTF-8 bytes explicitly before the cipher sees it.
>
> The symptom is a tag or save payload that stores as mojibake, or error `201`
> (`INVALID_ENCRYPTION`) if the mangling breaks the cipher outright. Both mean the encoding is
> wrong on the client. A *database*-level error is a different thing entirely and does not
> indicate an encryption fault — by then your payload has already decrypted and parsed.

---

### encryptObject(obj)

#### Purpose:
Encrypts a structured object rather than a string. This is the form the request serializer uses when encrypting a secure component.

#### Parameters:
`obj`
- **Description**: The object to encrypt — for a secure component, `{ component: <name>, parameters: <params> }`
- **Type**: Object/Dictionary
- **Required**

#### Returns:
The encrypted string, or null if encryption fails.

#### Behavior:
- Encode `obj` to a JSON string
- Pass that string to `encryptData()`
- Return the result

#### Notes:
- Provide **both** this and `encryptData()`. Callers almost always have an object, and making each of them serialize it first invites inconsistent encoding — the encrypted payload must be byte-identical to what the server expects, so the JSON encoding step belongs in one place.
- Returning null rather than throwing lets the caller decide. A component that cannot be encrypted must not be sent in plaintext, so the serializer's job is to fail the request, not to fall back.

---

## Private Methods 
These are methods hidden from other scripts and used only internally.

### sendRequest(toExecute, openInBrowser, callback, thisArg)

#### Purpose:
Handles the communication between the client and server. Sends requests, and processes the results into local model objects.

#### Parameters:
`toExecute`
- **Description**: One or more **Execute** objects to send to the server.
- **Type**: A `NewgroundsIO.models.objects.Execute` object, or an array/list of `NewgroundsIO.models.objects.Execute` objects.
- **Required**

`openInBrowser`
- **Description**: If true, we need to launch this request in a new browser window. Otherwise it can be sent in the background.
- **Type**: Boolean
- **Optional**
- **Default Value**: false

`callback`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home.md#asynchronous-design-callbacks-promises-and-binding).
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior: 
**Prepare the request:**
- Create new `NewgroundsIO.models.objects.Request` called `requestModel`
- Set `requestModel.core` to this Core instance
- **Set the request's identity fields.** Without these the gateway cannot tell which app
  is calling or which user is signed in, so *nothing will authenticate*:
  - Set `requestModel.app_id` to this Core's `appId`
  - Set `requestModel.debug` to this Core's `useDebugMode`
  - If this Core has an app state, with a session, whose `id` is not null:
    - Set `requestModel.session_id` to `appState.session.id`
    - Note the check is on the session **id**, not on the session object. A Core always has
      a session object; it just may not have an id yet.
- If `toExecute` is an array/list:
  - Only if it is **not empty**, call `requestModel.setExecuteList(toExecute)` to attach the components
  - An empty list must not be attached — see the inclusion rules below
- Otherwise, if `toExecute` is not null:
  - Call `requestModel.setExecute(toExecute)` to attach the component
- Convert to JSON string:
  - Build the plain request object (see **Request payload inclusion rules** below).
    This is also where secure components get encrypted.
  - Use your JSON encoder to convert the object to `requestString`

> **Where this logic belongs.** Building the payload is serialization, not model behavior, so
> it should live in a request helper rather than on the `Request` model itself. See
> [Model-Generation](Model-Generation) for the split. The reference libraries call a
> `HttpRequestHelper.buildGatewayRequestObject(requestModel)`.

#### Request payload inclusion rules:

The gateway distinguishes *absent* from *null*, so the payload is not a straight dump of the
model's properties. Emit exactly:

| Field | When to include |
|---|---|
| `app_id` | **Always** |
| `session_id` | Only when not null |
| `debug` | **Only when `true`** — omit entirely when false |
| `echo` | Only when not null |
| `execute` | Always; a single object or an array, matching what was attached |

Sending `debug: false` or `session_id: null` is not equivalent to omitting them. In particular
a debug-flagged request is validated differently by the server, so emitting the key
unconditionally changes behavior for every release build.

**What a real request looks like on the wire.** Two captures the gateway accepted, useful for
comparing against your own serializer's output. A debug build:

```json
{"debug":true,"execute":{"secure":"kItsdTH/pUWSGRdb…"},"session_id":"41589509.7dafbc65…","app_id":"61512:1uYiEl7d"}
```

and a non-debug build of the same call — note that `debug` is **absent entirely**, not `false`:

```json
{"execute":{"secure":"tMy4enlweAlj…"},"session_id":"08455866.2945faa3…","app_id":"59735:NNSlBwZV"}
```

Both omit `echo`, which was never set. Key order does not matter. The secure component's
execute object has been replaced wholesale by `{"secure": "…"}` — see
[encryptData](#encryptdatatext) for what is inside it.

**Send the request:**
- Choose your HTTP method:
  - Fetch API: Send `requestString` as the request body
  - POST form: Send `requestString` as the `request` parameter

- If `openInBrowser` is true:
  - Open `GATEWAY_URL` in a new browser window with the request
  - Call `callback` with null (redirects don't return responses)
  - Return

**Handle the response:**
- Create new `NewgroundsIO.models.objects.Response` called `responseModel`
- Set `responseModel.core` to this Core instance

- Check HTTP response code:
  - If NOT in 200-299 range:
    - Set `responseModel.error` to `NewgroundsIO.Errors.getError(responseCode)`
  - If in 200-299 range:
    - Try to decode response as JSON into `jsonObject`:
      - If decode fails:
        - Set `responseModel.error` to `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE, "Unable to parse JSON response")`
      - If decode succeeds:
        - Import the response (see the ordered steps below)

- Call `callback` with `responseModel`

#### Importing the response

This is more than one `importFromObject()` call, and the order is load-bearing. Like request
building, it belongs in a helper rather than on the `Response` model — the reference libraries
use an `HttpResponseHelper.importResponseObject()`.

1. **Take `result` out of the decoded object before the base import.** The base import walks
   declared properties and casts them; handed a raw result payload it will try to cast data it
   has no type for. Remove it, import the rest, then deal with it separately.

2. **Run the base import** for the response's own properties (`success`, `error`, and so on).

3. **Build the typed result models.** For each entry: read its component name, ask the object
   factory for the matching result model, import the entry into it, and pass it to
   `appState.setValueFromResult()`. Collect into a list or single value and call the matching
   setter. An unrecognized component name yields null from the factory — skip it rather than
   failing the whole response.

4. **Propagate a response-level error into results that have none.** If the response carries an
   error and a result does not, copy it down.

Step 4 must run **after** step 2, so what gets copied is the typed Error model rather than the
raw dictionary it was decoded from.

**Why step 4 exists:** a transport-level failure produces an error on the response and results
with empty `error` slots. Callers that check the result — which is most of them, since that is
where component outcomes live — would otherwise see no error at all and treat the call as having
quietly returned nothing.

If the import fails partway, set `responseModel.error` to
`Errors.getError(Errors.INVALID_RESPONSE)` rather than returning a half-populated model.

**Note**: Step 3's `appState.setValueFromResult()` call is what keeps cached medals, scoreboards
and save slots in sync with the server. Skip it and those caches silently never update.
