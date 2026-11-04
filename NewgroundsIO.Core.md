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
app-state update that follows a response. [NGIO](NGIO) delegates almost everything to it,
and [AppState](NewgroundsIO.AppState) uses it to queue and execute. It hands request
building to [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) and response parsing to
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper), builds every model through the
[object factory](Model-Generation#object-factory-pattern), and reports failures with
[Errors](NewgroundsIO.Errors) codes.

Build order: step 7. *Not* first, even though it's the class most developers open first. See
[Home: Recommended Build Order](Home#recommended-build-order). It needs the object factory,
the generated models, and both serialization helpers, and none of those exist early on. Its
constructor also creates an `AppState`, so those two reference each other. Expect to need a
forward declaration rather than a clean split.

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
- **Notes**: Bump it when you release a change. It's worth logging at init alongside the app id and build version. When someone reports a bug against "the Newgrounds.io library", this is what tells you which library, and which revision of it, they actually have.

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
- **Notes**: Always implement this property and its constructor parameter. Whether a *value* actually gets supplied is up to the developer using the library. The only thing that consumes it is the `App.getCurrentVersion` and `clientDeprecated` update-check system (see [loadClientDeprecated](NGIO#loadclientdeprecatedcallback-thisarg)), and it has no other effect on Core's behavior. Developers should leave it null unless they've defined a version in their Newgrounds project's "Version Control" settings. The server compares this value against that setting, so passing a build version while the project has none can make `App.getCurrentVersion` report the client as deprecated for no reason at all.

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
- **Notes**: This is separate from `useDebugMode`, and the two are easy to mix up. This one only affects *logging*, and changes nothing about what the server does. `useDebugMode` changes server behavior, so calls still execute but nothing gets saved. You can reasonably want either one without the other, which is why they're two flags.

### networkObserver
- **Description**: An optional callback that receives raw gateway traffic, called as `networkObserver(direction, detail)`.
- **Type**: Function, or null
- **Default Value**: null
- **Notes**: `debugNetworkCalls` can only write to a console, which is great while you're sitting there watching one and useless otherwise. An observer hands you the same packets as data, so you can attach them to a bug report, show them in a debug overlay, or check them against a failing test. The two settings are independent, so set either one, both, or neither.

  `direction` is one of `"request"`, `"response"`, or `"error"`. `detail` is the raw payload, or a description of the error.

  Swallow any exceptions the observer throws. It runs inside the transport callbacks, so letting it throw would abort a request or response mid-flight, and a mistake in logging code shouldn't break the call it was logging.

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
- A session object exists from construction onward, but it starts with a null id. So **"session is not null" does not mean "we have a session"**... the id check is the one that matters.
- This is what `ScoreBoard.getScores()` consults before applying a `social` filter, and what component validation uses for `requiresSession`.

---

### sessionId

A read/write accessor for the current session ID, provided as a convenience over reaching through `appState.session.id`.

**Reading**: return `appState.session.id`, or null if there is no app state or no session.

**Writing**: assign to `appState.session.id`. If no session object exists yet, build one through the object factory first, then assign. That way, setting an ID on a fresh Core works instead of failing silently.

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
- **Notes**: Accept this parameter regardless. It's the developer using the library who decides whether to pass a value, and the only thing that consumes it is the `App.getCurrentVersion` and `clientDeprecated` update-check system. They should leave it null unless they've set a version in their Newgrounds project's "Version Control" settings. Otherwise `App.getCurrentVersion` can come back flagging the client as deprecated when there was nothing to compare it against.

`useDebugMode`
- **Description**: Informs the core whether or not to operate in debug mode.
- **Type**: Boolean
- **Optional**  
- **Default Value**: false

#### Behavior:
- Save the values of `appId`, `encryptionKey`, `buildVersion` and `useDebugMode`.

- Set `appState` to a new `NewgroundsIO.AppState` instance using this **Core** instance.

**Note**: If your encryption implementation uses binary keys, convert the `encryptionKey` string to binary before saving it. Decode it with whichever encoding your project uses: Base64 by default, or Hex if you've configured the project for Hex (see [Home](Home#encryption)). The key's encoding always matches the project's encoding setting, so don't decode it as Base64 while treating ciphertext as Hex, or the other way around.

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

**Queue the wrapper, not the component.** Wrapping at queue time instead of send time means the queue holds one uniform type, and `executeQueue()` becomes a straight batch-and-send rather than a loop that has to build things as it goes. It also pins down the identity of each entry at the moment it was queued, which is what keeps ordering predictable when components are being queued from several places.

That does **not** mean the parameters are frozen. `setComponent()` records the component and reads it again at send time, which is why encryption happens during serialization rather than here. See [Model Generation](Model-Generation#special-methods).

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
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home#asynchronous-design-callbacks-promises-and-binding).
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- If `componentQueue` is empty:
  - Call `callback` with **null**
  - Return

- **Partition first.** Walk `componentQueue` once and sort each entry into one of three groups, without modifying the queue as you go:
  - Entries whose wrapped component has `redirect` set to true go in the redirect list
  - Entries whose component returns an error from [getPreflightError()](NewgroundsIO.BaseComponent#getpreflighterror) go in the refused list, paired with that error
  - Everything else goes in `toExecute`

- **Clear `componentQueue`** now that the walk is finished, so nothing can execute twice.

- Send each entry in the redirect list on its own, via `executeComponent()`. Redirects navigate the browser instead of exchanging JSON, so they can't be batched with anything.

- If `toExecute` is empty:
  - If anything was **refused**, call `callback` with a response carrying a failed result for each refusal, then return. Answering null here would mean "nothing to do", which is the one thing that didn't happen
  - Otherwise call `callback` with **null** and return

- If anything was refused but `toExecute` is not empty, call `sendRequest(toExecute, false, ...)` with an internal callback that merges the refusals into the returned response, then hands that to `callback`

- Otherwise call `sendRequest(toExecute, false, callback)` to send the components in one request

> **A batch is partial by nature, so refuse per component and never the whole batch.** The gateway
> refuses individual components while still running their siblings, which is why `loadData` can ask
> for `medals` and `saveSlots` together and come back with just one of them. Local validation has to
> behave the same way. Dropping the whole request because one component lacks a session loses the
> medals that a signed-out title screen legitimately wanted.
>
> When merging, be aware that **order is not preserved** against the original queue. The server's
> results come first, then the refusals. Nothing reads results by position (they're matched by
> component name), so promising an interleaving that the two halves can't actually guarantee would
> be worse than just being upfront about it.
>
> If the request itself failed and no response came back at all, **return the transport failure
> as-is**. The refusals are still true, but reporting them on a response that doesn't exist dresses
> up a dead network as a partial success.

> **Do not clear the queue from inside the loop.** Modifying an array or list while you're iterating
> over it ranges from undefined to unpleasant depending on the language, and it's genuinely
> reachable here... a redirect anywhere but the last position sets it off. Partition, then clear,
> then act.

> **The empty-queue callback value is `null`, not an empty array or list.** Callers get a Response
> model on the normal path, so handing back an array or list on one branch means every caller has to
> test the type before using it. Null reads as "no response", which is exactly what happened.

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
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home#asynchronous-design-callbacks-promises-and-binding).
- **Type**: Any
- **Optional**
- **Default Value**: null

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- If `componentModel` has no `core` set, set it to this Core instance
- **Preflight the component**, covered just below. If it gets refused, call back with a synthesized failure response and return without sending anything
- Create new `NewgroundsIO.models.objects.Execute` called `executeModel`
- Set `executeModel.core` to this Core instance
- Call `executeModel.setComponent(componentModel)` to wrap the component for the server
- Call `sendRequest(executeModel, componentModel.redirect, callback)`

#### Refusing a component before it is sent

Call [getPreflightError()](NewgroundsIO.BaseComponent#getpreflighterror) first. If it returns an
error, the component has no chance of succeeding, so don't spend a request on it.

**Redirects are exempt.** They navigate the browser instead of exchanging JSON, so there's no
response to shape in the first place. That means the Loader family (`Loader.loadOfficialUrl`,
`Loader.loadMoreGames`, and friends), which are the only components with `redirect=true`.

**This is worth more than the one saved request.** A refusal decided locally resolves instantly,
with no network round trip, so the caller isn't sitting through latency for an outcome that was
already knowable. It also adds up at volume. The gateway limits requests per time window, so a game
calling `medal.unlock()` on every scoring event before a session exists burns through that budget
on calls that could never have succeeded, leaving less room for the ones that could.

> **Do not invent a new failure shape.** A locally-refused call has to be **indistinguishable from
> a server-refused one, except by how fast it arrives**: same `Response` shape, same result shape,
> same error codes. Get that right and nothing downstream needs a special case. The
> [three-level check](NewgroundsIO.AppState) in `loadData` and the
> [NGIO wrappers](NGIO#reading-a-components-outcome-the-three-failure-layers) read a synthesized
> refusal exactly the way they read a real one.
>
> A local error arriving in a different shape means every caller needs two code paths for one
> condition, which costs a lot more than the request ever did.

Build the refusal response like this:

- Create a `Response`, and set its `core` and `app_id`
- **Set `success` to `true`.** The *request* was fine; the component is the part that failed. That's exactly how the server reports "you are not logged in", and it puts the error at the layer callers are already checking. Reporting an envelope failure instead would claim the whole batch was rejected, which is a different and worse claim
- Build the matching result model. A component's `objectName` is `"Component.method"`, which is the same string the result factory keys on, split back into its two halves
- Set that result's `success` to `false`, and its `error` to the preflight error
- Attach it with `setResult()`

If the factory doesn't recognize the component name, it returns null. There's then no result to
carry the error, so leave the response's own `error` set rather than returning something silent.

> **The callback receives a `Response`, not a result.** Reach the result through
> `response.getResult()`, or `getResultList()` for a queue. This trips people up because the
> parameter often gets named `result`, and a component callback that treats its argument as a
> result model will read undefined properties on every single call.

---

### callComponent(componentPath, componentParams, callback, thisArg, callbackParams)

#### Purpose:
Convenience wrapper for the common "build one component, set some properties, run it" flow. It
takes a component path as a **string** instead of requiring the caller to know the model class,
which is what lets object models call the API without importing their own component classes.

Every wrapper method on the object models routes through this: `Medal.unlock()`,
`ScoreBoard.getScores()`, `ScoreBoard.postScore()`, `SaveSlot.saveData()`, and `SaveSlot.clearData()`.

#### Parameters:
`componentPath`
- **Description**: The component to run, written as `"Scope.method"`, e.g. `"Medal.unlock"`.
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
- Split `componentPath` on `.`, which has to produce exactly two parts.
  - If it doesn't, report an invalid-path error through the error path below and return.
- Create the component via the object factory, using the two parts as component name and method.
  - If the factory returns nothing, treat it as a "component not found" error and return.
- If `componentParams` is set, apply it to the component:
  - Prefer the component's own `importFromObject()` if it has one.
  - Otherwise copy each key onto the component, skipping keys the component doesn't declare.
- Wrap `callback` so that it is invoked with `thisArg` as its scope, receiving
  `(response, callbackParams)`.
- Call `executeComponent(component, wrappedCallback)`.

#### Error handling:
Failures here are *local*, either a malformed path or an unknown component, so there's no server
response to hand back. Invoke `callback` with an object carrying `success: false` and an `error`
describing the problem.

> **Note the shape difference.** On success, the callback's first argument is a `Response` model.
> On these local failures it's a plain object whose `error` is a **string**, not an `Error` model.
> A caller that unconditionally calls `response.getResult()` will break on the failure path. Guard
> for it, and lean toward failing loudly during development. Both of these conditions mean a
> hardcoded component path is wrong, which is a programming error rather than anything a player
> can cause.

#### Why `thisArg` and `callbackParams` both exist:

They solve different halves of the same problem. `thisArg` restores the *scope* that an internal
handler needs, while `callbackParams` carries the *developer's* callback and scope through to it.
A wrapper method uses both at once:

```
// Medal.unlock(callback, thisArg) - the developer's callback and scope get boxed up...
callbackParams = { callback: callback, thisArg: thisArg }

// ...and travel through callComponent to the model's own private handler, which runs
// with the Medal as its scope and unboxes them to notify the developer.
core.callComponent("Medal.unlock", { id: this.id }, this.onUnlock, this, callbackParams)
```

Without `thisArg`, `onUnlock` couldn't touch the medal it belongs to. Without `callbackParams`,
it would have nothing to call once it finished.

---

### encryptData(text)

#### Purpose:
Encrypts a text value (presumably a JSON string) into an encoded string to obfuscate secure components. Intended to make cheating harder.

This method is public so that Execute models can use it when handling secure components, and to facilitate testing encryption functionality.

> **If your platform's crypto API is asynchronous, that's fine.** Some platforms only offer
> async encryption, and a browser's `crypto.subtle` is the common example. On one of those,
> these methods can return a promise or future, and `sendRequest()` awaits it.
>
> That works because **encryption only ever happens inside a network call, which is already
> asynchronous.** Secure components don't get encrypted when they're built or queued.
> `setComponent()` records the component and its parameters, and the encryption happens later,
> during request serialization on the send path. Nothing synchronous is waiting on the result.
>
> That timing rule is there for a completely different reason: encrypting at queue time freezes
> the parameters and ships stale data (see
> [Model Generation](Model-Generation#encryption-happens-at-send-time-not-at-queue-time)).
> Sticking to it just happens to make an async cipher cost you nothing. Use your platform's
> native crypto rather than bundling a synchronous implementation to dodge the await.

#### Parameters:
`text`
- **Description**: The text to encrypt (presumably a JSON string).
- **Type**: String
- **Required**

#### Returns:
String - The encrypted/encoded data.

#### Behavior:
- With AES-128, the decoded `encryptionKey` must be exactly 16 bytes. If it isn't, fail here
  rather than encrypt: many crypto libraries quietly take a 24- or 32-byte key as AES-192 or
  AES-256, and the gateway can't read what comes out. The usual cause is a project whose API
  Tools are set to hex encoding while the port expects Base64 (a 32-character hex key decodes to
  24 bytes as Base64).
- Encrypt `text` using your encryption cipher (AES-128 or RC4) with the `encryptionKey`
- If the result is binary data:
  - Encode it to a string using Base64 or Hexadecimal encoding
- Return the encrypted/encoded string

#### The exact byte layout

Get any one of these wrong and the server rejects the payload with error `201`
(`INVALID_ENCRYPTION`). A wrong key produces that same `201`, so the two failures look identical
from the outside. Take these details from here rather than guessing at them.

**The key is encoded, not raw text.** Decode `encryptionKey` to bytes before you use it: as
Base64 under the default project setting, which is what the test vectors below assume, or as Hex
if your project is configured for Hex encoding (see [Home](Home#encryption); the key and the
ciphertext always use the same one). For AES-128, the decoded key is exactly **16 bytes**, and
that's the giveaway... `qsqKxz5dJouIkUNe3NBppQ==` decodes to 16 of them. Using the ASCII bytes of
the key *string* is the obvious wrong turn here, and it fails with `201`.

**AES-128-CBC:**

1. Generate a **random 16-byte IV** for every call. Do not reuse one, and do not use a fixed IV.
2. Encrypt the UTF-8 bytes of `text` with AES-128 in **CBC** mode, **PKCS#7** padding.
3. Concatenate **IV bytes first, then ciphertext bytes**.
4. Base64-encode that concatenation **as one unit**. Do not encode the two halves separately.

Decryption is the mirror: Base64-decode, take the first 16 bytes as the IV, the rest as
ciphertext.

**RC4:** Base64-decode the key the same way, encrypt the plaintext bytes, then Base64-encode the
result. There's no IV and no padding.

#### Test vectors

These let you verify your cipher **offline**, which you otherwise can't do at all. The only
other way to check is asking the live gateway and seeing whether it says yes or no.

**AES-128-CBC.** This exact payload was sent to the gateway and accepted, unlocking medal
`88364` and returning `success: true`. So this is the format the server accepts, not just the
format that one particular library happens to produce.

| | |
|---|---|
| Key (Base64) | `1FjdwbrBGZ4oBZuMPhXqBQ==` |
| Key (hex, 16 bytes) | `d458ddc1bac1199e28059b8c3e15ea05` |
| Plaintext (54 bytes, UTF-8) | `{"component":"Medal.unlock","parameters":{"id":88364}}` |
| IV (hex, 16 bytes) | `908b6c7531ffa5459219175b27ed32fe` |
| Padding | PKCS#7, 10 bytes of `0x0a` |
| **Output (Base64)** | `kItsdTH/pUWSGRdbJ+0y/v9hKfd3JYAUoiye4QP/oOdMuCUyRwJ/NLpPCyP21nVhMSV74ZbV8aNT47BkzAxgJ+Mw3dGhy3TFYi8MnDYE6xo=` |

Two tests to write from it:

- **Decrypt**, which is the important one: the key plus that output has to produce exactly that
  plaintext. This one assertion exercises key decoding, IV extraction, CBC mode, PKCS#7 padding,
  and Base64 all at once. It doesn't need you to control the IV, so it works against any
  implementation.
- **Encrypt with a pinned IV**: feeding in the IV above has to reproduce the output **byte for
  byte**. That's only possible if your cipher lets you inject an IV. If it doesn't, fall back to
  a round-trip test: encrypt with a random IV, then decrypt your own output.

**RC4.** Same story: this one was sent to the gateway and accepted, unlocking medal `83010`.

| | |
|---|---|
| Key (Base64) | `UtKQ/4YaJ9qxl/0k1qPjMQ==` |
| Key (hex, 16 bytes) | `52d290ff861a27dab197fd24d6a3e331` |
| Plaintext (54 bytes, UTF-8) | `{"component":"Medal.unlock","parameters":{"id":83010}}` |
| **Output (Base64)** | `tMy4enlweAljLzb8Aiab3ErWHjz2gLpMSjEJIzf6oFigx+TkV3sXabO2p5g3Rtf9TseZRcXo` |

RC4 is symmetric, so one test covers both directions. Encrypting the plaintext has to reproduce
the output exactly, and decrypting the output has to reproduce the plaintext. Notice that the
ciphertext is **54 bytes, the same length as the plaintext**, which is the quickest way to
confirm you've added neither an IV nor padding.

> **The plaintext is the execute object**, not the whole request. That means `component` and
> `parameters`, and nothing else. No `echo`, no `session_id`, no `app_id`; those all stay
> outside, on the request. The encrypted string then gets wrapped as `{"secure": "<output>"}` in
> place of the execute object.

> **For non-ASCII text, encrypt UTF-8 bytes, not UTF-16 code units.** Medal unlocks are pure
> ASCII, so this never comes up there, but `CloudSave.setData` payloads and scoreboard tags both
> carry user-entered text. A language whose "characters" are UTF-16 code units will quietly
> produce one byte where UTF-8 needs two, and `é` (U+00E9) is the cheapest case to test with.
> Encode the string to UTF-8 bytes explicitly, before the cipher ever sees it.
>
> You'll notice this as a tag or save payload that stores as mojibake, or as error `201`
> (`INVALID_ENCRYPTION`) if the mangling breaks the cipher outright. Either way, the encoding is
> wrong on the client. A *database*-level error is a completely different thing and doesn't point
> at an encryption fault, because by that point your payload has already decrypted and parsed.

---

### encryptObject(obj)

#### Purpose:
Encrypts a structured object rather than a string. This is the form the request serializer uses when encrypting a secure component.

#### Parameters:
`obj`
- **Description**: The object to encrypt. For a secure component, that's `{ component: <name>, parameters: <params> }`
- **Type**: Object or Dictionary
- **Required**

#### Returns:
The encrypted string, or null if encryption fails.

#### Behavior:
- Encode `obj` to a JSON string
- Pass that string to `encryptData()`
- Return the result

#### Notes:
- Provide **both** this and `encryptData()`. Callers almost always have an object on hand, and making every one of them serialize it first invites inconsistent encoding. The encrypted payload has to be byte-identical to what the server expects, so the JSON encoding step belongs in exactly one place.
- Returning null rather than throwing leaves the decision to the caller. A component that can't be encrypted must never be sent in plaintext, so the serializer's job here is to fail the request, not to fall back to something else. See `sendRequest()` for how that failure reaches the caller.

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
- **Description**: Context to invoke `callback` in. Optional in languages with closures - see [Home](Home#asynchronous-design-callbacks-promises-and-binding).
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
  - Remember the current `appState.session.id` as `sentSessionId` (null if there's no app state,
    session, or id). Read it now, while the request is being built, not when the response
    arrives: the player can sign out while the request is in flight, and the response import
    needs to know which session the request was about.
  - If `sentSessionId` is not null:
    - Set `requestModel.session_id` to `sentSessionId`
    - Note that the check is on the session **id**, not on the session object. A Core always
      has a session object; it just might not have an id in it yet.
- If `toExecute` is an array or list:
  - Only if it's **not empty**, call `requestModel.setExecuteList(toExecute)` to attach the components
  - Never attach an empty array or list. See the inclusion rules below
- Otherwise, if `toExecute` is not null:
  - Call `requestModel.setExecute(toExecute)` to attach the component
- Convert to JSON string:
  - Build the plain request object (see **Request payload inclusion rules** below).
    This is also where secure components get encrypted.
  - If building it fails because a secure component couldn't be encrypted (the serializer
    throws), send nothing. Create a new `NewgroundsIO.models.objects.Response`, set its `core`,
    set its `error` to `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_ENCRYPTION, <the
    serializer's message>)`, call `callback` with it, and return.
  - Use your JSON encoder to convert the object to `requestString`

> **Why a failed request, not a refused component.** Nothing reached the gateway, so nothing has
> been decided about any component in the request. This is the same shape a dropped connection
> produces: the response has an error and no results. That matters to callers that keep trying.
> [MedalUnlockQueue](NewgroundsIO.MedalUnlockQueue) keeps an unlock whose request failed this way
> and retries it, where a per-component refusal with a non-session error code would read as the
> gateway ruling on the medal, and the unlock would be dropped. A save keeps its local copy and
> reports partial success, the same as it would offline.

> **Where this logic belongs.** Building the payload is serialization, not model behavior, so it
> lives in [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) rather than on the `Request` model
> itself. Neither `Request` nor `Execute` carries any serialization overrides. See
> [Model Generation: Where serialization lives](Model-Generation#where-serialization-lives) for
> the reasoning. The call is `HttpRequestHelper.buildGatewayRequestObject(requestModel)`.

#### Request payload inclusion rules:

Emit exactly:

| Field | When to include |
|---|---|
| `app_id` | **Always** |
| `session_id` | Only when not null |
| `debug` | **Only when `true`**, omit entirely when false |
| `echo` | Only when not null |
| `execute` | Always; a single object or an array or list, matching what was attached |

This is a payload-size convention, not a functional requirement. For every top-level field,
including `app_id`, a `null` value is treated the same as an absent key. `debug: false` and an
omitted `debug` reach the same code path, and `session_id: null`, omitted, and `""` all produce
the same `code 102` "Missing required session_id". Follow the table above anyway, since it's the
smaller payload.

**On `session_id`, the boundary that matters is falsy vs. truthy, not present vs. absent.** The
gateway checks `session_id` with a plain truthy test, so `null`, `""`, `false`, and the literal
string `"0"` all collapse into "no session", the same as leaving the field out. A **non-empty but
invalid** session_id (unknown, expired, ended, or not in the session-id format at all) gets
`code 104` instead of `102`, still reported per component inside a successful envelope. Components
that don't use a session run normally.

```json
{"success": true, "app_id": "...", "result": {"component": "App.checkSession",
  "data": {"success": false, "error": {"message": "Illegal session_id: not-a-real-session", "code": 104}, "parameters": {}}}}
```

A session id of exactly `"0"` gets silently treated as "no session". That's not a practical
concern, since real session ids are long hex strings, but it's worth avoiding in test fixtures.

**What a real request looks like on the wire.** Here are two captures the gateway accepted,
useful for comparing against your own serializer's output. First, a debug build:

```json
{"debug":true,"execute":{"secure":"kItsdTH/pUWSGRdb..."},"session_id":"41589509.7dafbc65...","app_id":"61512:1uYiEl7d"}
```

and then a non-debug build of the same call. Note that `debug` is **absent entirely**, not `false`:

```json
{"execute":{"secure":"tMy4enlweAlj..."},"session_id":"08455866.2945faa3...","app_id":"59735:NNSlBwZV"}
```

Both omit `echo`, which was never set. Key order doesn't matter. The secure component's execute
object has been replaced wholesale by `{"secure": "..."}`; see [encryptData](#encryptdatatext)
for what's inside it.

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
    - Set `responseModel.error` to the error your status mapping produces, covered under
      **Turning an HTTP status into an error** below. Don't assume the status code *is* an error
      code.
  - If in 200-299 range:
    - Try to decode response as JSON into `jsonObject`:
      - If decode fails:
        - Set `responseModel.error` to `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_RESPONSE, "Unable to parse JSON response")`
      - If decode succeeds:
        - Import the response (see the ordered steps below)

- Call `callback` with `responseModel`

#### Turning an HTTP status into an error

The `Errors` constants were picked to mirror HTTP (400, 403, 404, 429, 500, 503, 504), so the
common codes map straight across. There are only two things you have to decide: what to do with a
status that has no matching constant, and what to do when there's **no status at all**.

**Map unrecognized codes by class, not to a generic error.** A 502 is still a server problem, and
a 418 is still a bad request:

| Status | Error |
|---|---|
| 400, 403, 404, 429, 500, 503, 504 | the matching `Errors` constant |
| any other 5xx | `SERVER_ERROR` |
| any other 4xx | `BAD_REQUEST` |
| **no status reported (0)**, or a 2xx that got this far | `INVALID_RESPONSE` |

**A missing status is not a server error.** Plenty of platforms report no HTTP status at all for a
failed request, and the browser plugin hosting a Flash movie almost never exposes one. Don't map
that to `SERVER_ERROR`. No status usually means *no reply arrived at all*, whether that's from
being offline, a DNS failure, a blocked domain, or a request that never left the machine. It
doesn't mean the server failed. Telling a player to contact Newgrounds support because their wifi
dropped is worse than admitting you don't know what happened.

Report `INVALID_RESPONSE` (505) instead, which only claims what you actually know. **The same goes
for when your own send call throws.** The request demonstrably never reached a server, so there's
no server to blame for it.

> A game branching on `error.code` for a failed request with no status will see 505 instead of
> 500. That's the intended reading: 500 means *the server said it failed*, and 505 means *no
> usable reply was obtained*.

**A status isn't enough on its own.** A 200 carrying an HTML error page, a proxy interstitial, or
a captive-portal login is a perfectly good HTTP response, and the only way to catch those is to
inspect the body. That's why the JSON decode below has to be strict. See
[Decoding requirements](#decoding-requirements).

#### Decoding requirements

Your JSON decoder sits on both ends of this library, and two of its properties really matter:

- **Reject trailing content.** `{"a":1}<html>...` has to fail, not parse as `{"a":1}`. A lenient
  scanner that stops at the end of the first value will turn a captive-portal page, or a PHP
  warning prepended to a real response, into something that looks like a plausible success. A
  decoder that returns the number `0` for a page of HTML is the same bug wearing a more confusing
  costume.
- **Accept exponent notation, because your own encoder produces it.** Any language whose
  number-to-string conversion switches to exponent form for very small or very large values will
  write `1e-7` into a cloud save. If the decoder's number scanner doesn't handle `e` or `E` with
  an optional sign, **the library can't read back what it just wrote**. Round-trip the extremes of
  your platform's number range through encode and then decode, and compare the results. Don't
  assume it works.

#### Importing the response

At this point you have two things in hand: `jsonObject`, the gateway's decoded JSON, and
`responseModel`, the empty `Response` created just above. This step turns the first into the
second. When it's finished, `responseModel` carries the response's own fields (`success`, `error`,
`app_id`, and so on) plus one fully-typed result model per entry in `jsonObject.result`: a
`Medal.unlockResult`, a `ScoreBoard.getScoresResult`, whatever the component was. Never a raw
object or dictionary.

Like request building, this lives outside the model, in
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper). The call is
`HttpResponseHelper.importResponseObject(responseModel, jsonObject, sentSessionId)`, and it does
four things in a fixed order:

1. Pull `result` out of `jsonObject` before anything else touches it.
2. Base-import what's left onto `responseModel`.
3. Turn each pulled-out entry into a typed result model, sync it into `AppState` (unless it's a
   session result for a session the app no longer holds), and attach the finished set to
   `responseModel`.
4. Copy `responseModel.error` onto any attached result that has no error of its own.

The order is not arbitrary, and each step sets up something the next one needs. The
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper#behavior-the-four-steps-in-this-order) page
is the full specification, including why step 3 imports each entry's `data` object rather than the
entry itself, and why step 4 has to run after the base import. Implement from that page, not from
this list.

**If the import fails partway** through any of it, set `responseModel.error` to
`Errors.getError(Errors.INVALID_RESPONSE)` rather than returning a half-populated model.
