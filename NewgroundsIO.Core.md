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
  - If yes: Add `componentModel` to the `componentQueue`
  - If no: Throw an error: "Component queue limit exceeded"

---

### executeQueue(callback)

#### Purpose:
Passes one or more components to the server for execution and sends back the results.

#### Parameters:
`callback`
- **Signature**: `callback(responseModel)`
- **Type**: Function
- **Optional**

#### Returns:
Nothing. Response will be passed to `callback`.

#### Behavior:
- If `componentQueue` is empty:
  - Call `callback` with an empty array
  - Return

- Create empty array `toExecute`

- For each `componentModel` in `componentQueue`:
  - If `componentModel.redirect` is true:
    - Clear `componentQueue`
    - Execute this component separately (redirects open in browser windows)
    - Call `executeComponent(componentModel, callback)`
  - Otherwise, if `componentModel.redirect` is false:
    - Create new `NewgroundsIO.models.objects.Execute` called `executeModel`
    - Set `executeModel.core` to this Core instance
    - Call `executeModel.setComponent(componentModel)` to wrap the component
    - Add `executeModel` to `toExecute` array

- Clear `componentQueue` (we don't want these executing again).

- If `toExecute` is empty:
  - Call `callback` with an empty array
  - Return

- Call `sendRequest(toExecute, false, callback)` to send all components at once

---

### executeComponent(componentModel, callback)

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

---

## Private Methods 
These are methods hidden from other scripts and used only internally.

### sendRequest(toExecute, openInBrowser, callback)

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
        - Set `responseModel.error` to `NewgroundsIO.Errors.getError(NewgroundsIO.Errors.INVALID_REQUEST, "Unable to parse JSON response")`
      - If decode succeeds:
        - Call `responseModel.importFromObject(jsonObject)` to populate all result models

- Call `callback` with `responseModel`

**Note**: The Response model will automatically call `appState.setValueFromResult()` for each result during import to update local state.
