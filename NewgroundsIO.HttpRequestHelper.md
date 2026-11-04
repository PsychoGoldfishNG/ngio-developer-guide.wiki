# HttpRequestHelper

## Namespace:
`NewgroundsIO`

## Overview

**HttpRequestHelper** turns a populated `Request` model into the plain object the gateway
expects on the wire, encrypting any secure components along the way.

It exists so that request building and encryption stay **out of the model classes**. `Request`
and `Execute` are declarative models, meaning properties, identity members, and validation, and
nothing else. They carry **no** `prepareForJson()` or `importFromObject()` overrides. The wire
format gets assembled here instead, by reading those models' accessors directly.

It is meant to be used as a static class, or as a free function on platforms that don't have
those (covered under Port variations). It holds no state.

This document describes **what the class does and why**, not how it is written in any specific
programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **One place for the wire format** - Everything the gateway sees on the request side is built
  here. When the protocol changes, that's one file to update instead of several models that all
  have to keep agreeing with each other.
- **Keep `Core`'s secrets out of the models** - Request building needs the app id, the debug
  flag, the session id, and the encryption key. All of those live on [Core](NewgroundsIO.Core).
  A model that reached for them would have to know `Core`'s internals.
- **Encrypt at send time, never at queue time** - Secure components are recorded, not enciphered,
  when they are built or queued. Encryption happens here, during serialization. See
  [Model Generation: Encryption happens at send time](Model-Generation#encryption-happens-at-send-time-not-at-queue-time).

---

## Where it sits

[Core](NewgroundsIO.Core#sendrequesttoexecute-openinbrowser-callback-thisarg) calls this
helper from `sendRequest()`, immediately before JSON-encoding the request:

```
CREATE plainObject AS HttpRequestHelper.buildGatewayRequestObject(requestModel)
CREATE requestString AS JSON_ENCODE(plainObject)
```

Build order: step 6, alongside `Core`. See
[Home: Recommended Build Order](Home#recommended-build-order). It depends on the generated
`Request` and `Execute` models, the [object factory](Model-Generation#object-factory-pattern),
and, for encryption, [Core](NewgroundsIO.Core). Core also depends on it, so the two get built
together rather than one strictly before the other.

---

## Public API

### buildGatewayRequestObject(requestModel)

#### Purpose:
Convert a `Request` model into the plain object or dictionary the gateway expects, ready to be
JSON-encoded.

#### Parameters:
`requestModel`
- **Description**: A `Request` model with its identity fields set (`app_id`, `debug`,
  `session_id`) and its execute payload attached via `setExecute()` or `setExecuteList()`.
- **Type**: `NewgroundsIO.models.objects.Request`
- **Required**

#### Returns:
A plain object or dictionary. Not a JSON string; the caller does the encoding.

#### Behavior:
- Create a new, empty object or dictionary. Call it `requestObject`.
- Apply the **payload inclusion rules** below to populate its top-level fields.
- Attach the execute payload to `requestObject`:
  - If `requestModel.executeIsList()` is true: create an empty array or list, then for each entry
    in `getExecuteList()` append `buildExecuteObject(entry)` to it. Set `requestObject`'s `execute`
    key to the finished array or list.
  - Otherwise, if `getExecute()` is not null, set `requestObject`'s `execute` key to
    `buildExecuteObject(getExecute())`.
  - `Request` holds **either** `execute` **or** `executeList`, never both, because the setters
    clear each other. Serialize whichever one is set.
- Return `requestObject`.

#### Request payload inclusion rules

Emit exactly:

| Field | When to include |
|---|---|
| `app_id` | **Always** |
| `session_id` | Only when not null |
| `debug` | **Only when `true`**, omit entirely when false |
| `echo` | Only when not null |
| `execute` | Always; a single object or an array or list, matching what was attached |

This is a **payload-size convention, not a functional requirement.** For every top-level field, a
`null` value and an absent key reach the same gateway code path. `debug: false` and an omitted
`debug` behave identically, and `session_id: null`, omitted, and `""` all produce the same
`code 102`. Follow the table anyway, since it's the smaller payload.

> **On `session_id`, the boundary that matters is falsy vs. truthy, not present vs. absent.** A
> non-empty but invalid session_id gets `code 104` ("invalid or expired") instead of the `code 102`
> a missing one gets.

[Core: Request payload inclusion rules](NewgroundsIO.Core#request-payload-inclusion-rules) has the
full picture: how the gateway actually tests each field, and captured debug and non-debug payloads
to compare your own serializer's output against.

---

### buildExecuteObject(executeModel)

#### Purpose:
Convert one `Execute` wrapper into wire format, encrypting it if the wrapped component is
secure. This one is internal to the helper, and `buildGatewayRequestObject()` is its only caller.

#### Parameters:
`executeModel`
- **Description**: An `Execute` wrapper. Its `component` and `parameters` were already populated
  by `Execute.setComponent()`. `component` is the full dotted path (`"Medal.unlock"`) taken from
  the component's `objectName`, and `parameters` is the component's own serialized output: its
  `propertyNames` only, never the transport flags.
- **Type**: `NewgroundsIO.models.objects.Execute`
- **Required**

#### Returns:
Either a plain execute object `{ component, parameters }`, or `{ secure: "<encrypted string>" }`.

#### Behavior:
- Build the plain form first: create a new object or dictionary (call it `plainExecute`) and populate
  it with two keys. Set `component` to `executeModel.component`, and `parameters` to
  `executeModel.parameters`.
- If the wrapped component is not null and its `isSecure` is true:
  - If `executeModel.core` is null, **throw**, with the message "Core is required for encrypting
    secure components." A secure component must never go out in plaintext, and there's nothing
    the caller can do to recover, so failing loudly is the right call.
  - Encrypt the **whole plain object** via `executeModel.core.encryptObject(plainExecute)`.
  - If that returns null, **throw**, with the message "A secure component couldn't be encrypted,
    so the request wasn't sent." Add the reason if your platform can tell you one (a missing
    cipher, a key of the wrong length). Never return `{ secure: null }`: the gateway can't read
    it, and the error it sends back ("Missing required component") points nowhere near the real
    cause. [Core](NewgroundsIO.Core) `sendRequest()` catches this and fails the request.
  - Return `{ secure: <encryptedString> }`, with no `component` and no `parameters`. Hiding both
    is the entire point of the wrapper.
- Otherwise return the plain form unchanged.

> **Encrypt the plain object as one unit, here, at serialization time.** Not per-field, and not
> back when the component was created or queued. `setComponent()` records the component and its
> parameters, and anything that changes between queueing and sending still has to take effect...
> which it can't if the `secure` blob was frozen early. See
> [Execute Model](Model-Generation#execute-model) and
> [Core: encryptData](NewgroundsIO.Core#encryptdatatext) for the byte layout and test vectors.

---

## Port variations

The signature above is the canonical one. Two deviations are both fine, as long as the
*output* object is identical:

- **`buildGatewayRequestObject(requestModel, core)`** - Pass `core` explicitly rather than
  reaching it through `executeModel.core`. This is the cleaner shape when your platform's
  encryption is asynchronous, as it is with a browser's `crypto.subtle`, because the helper can
  then return a promise or future for the send path to await.
- **A free function instead of a class** - Languages without static classes can expose
  `buildGatewayRequestObject` as a module-level function. Languages with static classes keep it
  as an `HttpRequestHelper` class with static methods. Either is idiomatic.

What must **not** vary: this logic never moves onto `Request` or `Execute` as a serialization
override. See [Model Generation: Where serialization lives](Model-Generation#where-serialization-lives).
