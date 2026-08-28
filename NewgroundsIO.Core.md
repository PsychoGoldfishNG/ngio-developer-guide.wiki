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

## Where it sits

`Core` is the hub: it owns the component queue, the network call, encryption, and the
app-state update that follows a response. [NGIO](NGIO.md) delegates almost everything to it,
and [AppState](NewgroundsIO.AppState.md) uses it to queue and execute. It hands request
building to [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) and response parsing to
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md), builds every model through the
[object factory](Model-Generation.md#object-factory-pattern), and reports failures with
[Errors](NewgroundsIO.Errors.md) codes.

Build order: step 7 — *not* first, despite being the class most developers open first. See
[Home → Recommended Build Order](Home.md#recommended-build-order). It needs the object factory,
the generated models and both serialization helpers, none of which exist early. Its constructor
also creates an `AppState`, so the two are mutually referential; expect a forward declaration
rather than a clean split.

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
- **Notes**: Always implement this property and its constructor parameter. Whether a *value* is supplied is up to the developer using the library: it is only consumed by the `App.getCurrentVersion`/`clientDeprecated` update-check system (see [loadClientDeprecated](NGIO.md#loadclientdeprecatedcallback-thisarg)), and has no other effect on Core's behavior. The developer should leave it null unless they have defined a version in their Newgrounds project's "Version Control" settings — the server compares this value against that setting, so passing a build version while the project has none can make `App.getCurrentVersion` report the client as deprecated for no reason.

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
- **Description**: An array or list used to queue components that will be executed on the server in a single request.
- **Type**: Array or List
- **Default Value**: An empty array or list

---

## Public Properties
These properties can be read and modified by other scripts.

### useDebugMode
- **Description**: Informs the core whether or not to operate in debug mode. In debug mode, component calls will return expected results, but will not actually record anything on the server. Useful for testing features like medal unlocks, save slots, or score posts, without actually recording them on your account.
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
- **Notes**: Accept this parameter regardless; it is the developer using the library who decides whether to pass a value. It is only consumed by the `App.getCurrentVersion`/`clientDeprecated` update-check system. They should leave it null unless they have set a version in their Newgrounds project's "Version Control" settings, or `App.getCurrentVersion` can come back flagging the client as deprecated when there is nothing to compare against.

`useDebugMode`
- **Description**: Informs the core whether or not to operate in debug mode.
- **Type**: Boolean
- **Optional**  
- **Default Value**: false

#### Behavior:
- Save the values of `appId`, `encryptionKey`, `buildVersion` and `useDebugMode`.

- Set `appState` to a new `NewgroundsIO.AppState` instance using this **Core** instance.

**Note**: If your encryption implementation uses binary keys, convert the `encryptionKey` string to binary before saving it, decoding it with whichever encoding your project uses — Base64 by default, or Hex if you've configured the project for Hex (see [Home](Home.md#encryption)). The key's encoding always matches the project's encoding setting, so don't decode it as Base64 while treating ciphertext as Hex, or vice versa.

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

- **Partition first.** Walk `componentQueue` once and sort each entry into one of three groups, without modifying the queue:
  - Entries whose wrapped component has `redirect` set to true → the redirect list
  - Entries whose component returns an error from [getPreflightError()](NewgroundsIO.BaseComponent.md#getpreflighterror) → the refused list, paired with its error
  - Everything else → `toExecute`

- **Clear `componentQueue`** now that the walk is finished, so nothing can execute twice.

- Send each entry in the redirect list on its own, via `executeComponent()`. Redirects navigate the browser rather than exchanging JSON, so they cannot be batched with anything.

- If `toExecute` is empty:
  - If anything was **refused**, call `callback` with a response carrying a failed result for each refusal, and return. Answering null here would mean "nothing to do", which is the one thing that did not happen
  - Otherwise call `callback` with **null** and return

- If anything was refused but `toExecute` is not empty, call `sendRequest(toExecute, false, …)` with an internal callback that merges the refusals into the returned response, then hands that to `callback`

- Otherwise call `sendRequest(toExecute, false, callback)` to send the components in one request

> **A batch is partial by nature — refuse per component, never the whole batch.** The gateway
> refuses individual components while running their siblings, which is why `loadData` can ask for
> `medals` and `saveSlots` together and get one of them. Local validation has to behave the same
> way: dropping the whole request because one component lacks a session loses the medals a
> signed-out title screen legitimately wanted.
>
> When merging, note that **order is not preserved** against the original queue — the server's
> results come first, then the refusals. Nothing reads results positionally (they are matched by
> component name), and promising an interleaving the two halves cannot guarantee would be worse
> than being plain about it.
>
> If the request itself failed and no response came back, **return the transport failure as-is**.
> The refusals are still true, but reporting them on a response that does not exist would dress up
> a dead network as a partial success.

> **Do not clear the queue from inside the loop.** Modifying an array or list while iterating it is
> undefined-to-unpleasant in most languages, and it is reachable here — a redirect anywhere but
> the last position triggers it. Partition, then clear, then act.

> **The empty-queue callback value is `null`, not an empty array or list.** Callers receive a Response
> model on the normal path, and handing back an array or list on one branch means every caller has to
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
- **Preflight the component** — see below. If it is refused, call back with a synthesized failure response and return without sending
- Create new `NewgroundsIO.models.objects.Execute` called `executeModel`
- Set `executeModel.core` to this Core instance
- Call `executeModel.setComponent(componentModel)` to wrap the component for the server
- Call `sendRequest(executeModel, componentModel.redirect, callback)`

#### Refusing a component before it is sent

Call [getPreflightError()](NewgroundsIO.BaseComponent.md#getpreflighterror) first. If it returns an
error, the component cannot possibly succeed, so do not spend a request on it.

**Redirects are exempt.** They navigate the browser rather than exchanging JSON, so there is no
response to shape. This is the Loader family (`Loader.loadOfficialUrl`, `Loader.loadMoreGames`, and
similar) — the only components with `redirect=true`.

**Why this is worth more than one saved request.** A refusal decided locally resolves instantly,
with no network round trip — the caller isn't waiting on latency for an outcome that was already
knowable. It also matters at volume: the gateway limits requests per time window, so a game calling
`medal.unlock()` on every scoring event before a session exists burns through that budget on calls
that could never succeed, leaving less room for the ones that could.

> ### The contract: do not invent a new failure shape
>
> A locally-refused call must be **indistinguishable from a server-refused one except by how fast it
> arrives**: same `Response` shape, same result shape, same error codes. Then nothing downstream
> needs a special case, and the [three-level check](NewgroundsIO.AppState.md) in `loadData` and the
> [NGIO wrappers](NGIO.md#reading-a-components-outcome-the-three-failure-layers) read a synthesized
> refusal exactly as they read a real one.
>
> A local error that arrived in a different shape would mean every caller needs two code paths for
> one condition — which costs more than the request ever did.

Build the refusal response like this:

- Create a `Response`, set its `core` and `app_id`
- **Set `success` to `true`.** The *request* was fine; the component is what failed. That is exactly how the server reports "you are not logged in", and it puts the error at the layer callers already check. Reporting envelope failure instead would claim the whole batch was rejected — a different and worse claim
- Build the matching result model: a component's `objectName` is `"Component.method"`, which is the same string the result factory keys on, split back into its two halves
- Set that result's `success` to `false` and its `error` to the preflight error
- Attach it with `setResult()`

If the factory does not recognise the component name it returns null; there is then no result to
carry the error, so leave the response's own `error` set instead of returning something silent.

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

**The key is encoded, not raw text.** Decode `encryptionKey` to bytes before use — as Base64
under the default project setting (the test vectors below assume this), or as Hex if your
project is configured for Hex encoding (see [Home](Home.md#encryption); the key and the
ciphertext always use the same one). For AES-128 the decoded key is exactly **16 bytes** —
`qsqKxz5dJouIkUNe3NBppQ==` decodes to 16, which is the giveaway. Using the ASCII bytes of the
key *string* is the obvious wrong turn and fails with `201`.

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
- **Type**: Object or Dictionary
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
- **Type**: A `NewgroundsIO.models.objects.Execute` object, or an array or list of `NewgroundsIO.models.objects.Execute` objects.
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
- If `toExecute` is an array or list:
  - Only if it is **not empty**, call `requestModel.setExecuteList(toExecute)` to attach the components
  - An empty array or list must not be attached — see the inclusion rules below
- Otherwise, if `toExecute` is not null:
  - Call `requestModel.setExecute(toExecute)` to attach the component
- Convert to JSON string:
  - Build the plain request object (see **Request payload inclusion rules** below).
    This is also where secure components get encrypted.
  - Use your JSON encoder to convert the object to `requestString`

> **Where this logic belongs.** Building the payload is serialization, not model behavior, so
> it lives in [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) rather than on the `Request`
> model itself — `Request` and `Execute` carry no serialization overrides. See
> [Model-Generation → Where serialization lives](Model-Generation.md#where-serialization-lives)
> for the rationale. The call is
> `HttpRequestHelper.buildGatewayRequestObject(requestModel)`.

#### Request payload inclusion rules:

Emit exactly:

| Field | When to include |
|---|---|
| `app_id` | **Always** |
| `session_id` | Only when not null |
| `debug` | **Only when `true`** — omit entirely when false |
| `echo` | Only when not null |
| `execute` | Always; a single object or an array or list, matching what was attached |

This is a payload-size convention, not a functional requirement. A `null` value is treated
identically to an absent key for every top-level field. `debug: false` and an omitted `debug`
reach the same code path; `session_id: null`, omitted, and `""` all produce the same
`code 102` "Missing required session_id". Follow the table above anyway — it's the smaller
payload. The same null-equals-absent rule applies to every top-level field, including `app_id`.

**The real boundary is falsy vs. truthy on `session_id`, not present vs. absent.** The
gateway checks `session_id` with a plain truthy test, so `null`, `""`, `false`, and the
literal string `"0"` all collapse into "no session," same as omitting the field. A
**non-empty but invalid** session_id, by contrast, fails completely differently: a top-level
error that aborts the whole request, rather than the per-component `code 102` you get from a
falsy one:

```json
{"success": false, "error": {"message": "Illegal session_id: not-a-real-session", "code": 0}}
```

A session id of exactly `"0"` would silently be treated as "no session." Not a practical
concern — real session ids are long hex strings — but avoid it in a synthetic/test
session_id.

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
    - Set `responseModel.error` to the error your status mapping produces — see
      **Turning an HTTP status into an error** below. Do not assume the status code *is* an error
      code.
  - If in 200-299 range:
    - Try to decode response as JSON into `jsonObject`:
      - If decode fails:
        - Set `responseModel.error` to `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE, "Unable to parse JSON response")`
      - If decode succeeds:
        - Import the response (see the ordered steps below)

- Call `callback` with `responseModel`

#### Turning an HTTP status into an error

The `Errors` constants were chosen to mirror HTTP — 400, 403, 404, 429, 500, 503, 504 — so the
common codes map straight across. The two things that need deciding are what to do with a status
that has no constant, and what to do when there is **no status at all**.

**Map unrecognized codes by class, not to a generic error.** A 502 is still a server problem and a
418 is still a bad request:

| Status | Error |
|---|---|
| 400, 403, 404, 429, 500, 503, 504 | the matching `Errors` constant |
| any other 5xx | `SERVER_ERROR` |
| any other 4xx | `BAD_REQUEST` |
| **no status reported (0)**, or a 2xx that got here | `INVALID_RESPONSE` |

**A missing status is not a server error.** Many platforms report no HTTP status for a failed
request — the browser plugin hosting a Flash movie almost never exposes one. Do not map that to
`SERVER_ERROR`: no status usually means *no reply arrived at all* — offline, DNS failure, a
blocked domain, a request that never left the machine — not that the server failed. Telling a
player to contact Newgrounds support because their wifi dropped is worse than admitting you do
not know.

Report `INVALID_RESPONSE` (505) instead, which claims only what is actually known. **This applies
equally when your own send call throws** — the request demonstrably never reached a server, so
there is no server to blame.

> Games branching on `error.code` for a failed request with no status will see 505 rather than 500.
> That is the intended reading: 500 means *the server said it failed*, 505 means *no usable reply
> was obtained*.

**A status is not enough on its own.** A 200 carrying an HTML error page, a proxy interstitial or
a captive-portal login is a perfectly good HTTP response, and only inspecting the body catches
those. That is why the JSON decode below has to be strict — see
[Decoding requirements](#decoding-requirements).

#### Decoding requirements

Your JSON decoder sits on both ends of this library, and two of its properties are load-bearing:

- **Reject trailing content.** `{"a":1}<html>…` must fail, not parse as `{"a":1}`. A lenient
  scanner that stops at the end of the first value turns a captive-portal page or a PHP warning
  prepended to a real response into a plausible-looking success. A decoder that returns the
  number `0` for a page of HTML is the same bug in a more confusing form.
- **Accept exponent notation, because your own encoder emits it.** Any language whose number-to-
  string conversion switches to exponent form for very small or very large values will write
  `1e-7` into a cloud save. If the decoder's number scanner does not handle `e`/`E` with an
  optional sign, **the library cannot read back what it just wrote**. Round-trip the extremes of
  your platform's number range through `encode` → `decode` and compare; do not assume.

#### Importing the response

This step takes the two things already in hand at this point — `jsonObject`, the gateway's
decoded JSON, and `responseModel`, the empty `Response` instance created just above — and turns
the first into the second. By the time it's done, `responseModel` carries the response's own
fields (`success`, `error`, `app_id`, ...) *and* one fully-typed result model per entry in
`jsonObject.result` (a `Medal.unlockResult`, a `ScoreBoard.getScoresResult`, whatever the
component was) — never a raw object or dictionary.

That happens in four steps, all mutating `responseModel`, and the order **must be followed** —
each step sets up something the next one needs. Like request building, this lives in
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md) rather than on the `Response` model
itself — the call is
`HttpResponseHelper.importResponseObject(responseModel, jsonObject)`. The steps below are the
summary; that page is the full specification.

**Step 1 — Pull `result` out of `jsonObject`, before anything else touches it.**
The base import (step 2) walks `responseModel`'s declared properties and casts each one by its
type. `result` isn't a declared property with a known type, so if it's still in `jsonObject` when
the base import runs, the importer will try to cast data it has no type for. Remove it now, hold
onto it, and handle it separately in step 3.

**Step 2 — Base-import what's left of `jsonObject` onto `responseModel`.** This sets
`responseModel.success`, `.error`, `.app_id`, and so on directly from the matching JSON fields.

**Step 3 — Turn each entry you pulled out in step 1 into a typed model, and attach it to
`responseModel`.** For every entry:

1. Read the entry's component name (e.g. `"Medal.unlock"`).
2. Ask the object factory for the matching result model (e.g. a `Medal.unlockResult` instance).
3. Import the entry's **`data` object** into that instance — not the entry itself. (See below
   for why.)
4. Pass the built model to `appState.setValueFromResult()`. This is what keeps cached medals,
   scoreboards, and save slots in sync with the server — skip this call and those caches
   silently stop updating.

An unrecognized component name gets `null` back from the factory — skip that one entry (don't
collect it below) rather than failing the whole response.

**Then attach the result(s) to `responseModel` — once, not per entry:**
- If `jsonObject.result` was an array or list, you built one model per entry above. Collect those
  into a local array or list as you go, and once the loop is done, call
  `responseModel.setResultList(...)` a single time with the whole thing.
- If `jsonObject.result` was a single object, there was only one model to build — call
  `responseModel.setResult(...)` with it directly.

> **Why `data`, and not the entry itself?** A wire `Result` entry carries two *different*
> success/error signals, nested inside each other:
> ```json
> {"component": "Medal.unlock", "success": ..., "error": ...,
>  "data": {"success": ..., "error": ..., "medal": {...}}}
> ```
> The **outer** `success`/`error` say whether the request envelope itself was well-formed — on
> real traffic these are normally absent entirely. The **actual outcome of the component call**
> — whether the medal actually unlocked — lives one level down, in `data.success`/`data.error`.
> Import `data` alone. If you merge or overwrite it with the outer pair instead, a real
> `data.success: false` gets stomped by the (usually absent) outer value, and every result ends
> up reporting `success: false` no matter what actually happened.

**Step 4 — Fill in missing result errors, using `responseModel.error`.**
If `responseModel.error` is set and one of its attached results has no `error` of its own, copy
`responseModel.error` onto that result. **This has to happen after step 2** — copying before the
base import runs would copy the raw decoded object or dictionary instead of the typed `Error` model
step 2 builds onto `responseModel`.

> **Why this step exists:** a transport-level failure sets an error on the *response* but leaves
> each *result*'s `error` empty. Most callers check the result for the outcome, since that's
> where component-level success/failure actually lives — without this step, a failed call would
> look to them like it quietly succeeded with nothing to report.

**If the import fails partway** through any of this, set `responseModel.error` to
`Errors.getError(Errors.INVALID_RESPONSE)` rather than returning a half-populated model.
