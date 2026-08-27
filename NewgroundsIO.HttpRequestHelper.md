# HttpRequestHelper

## Namespace:
`NewgroundsIO`

## Overview

**HttpRequestHelper** turns a populated `Request` model into the plain object the gateway
expects on the wire, encrypting any secure components along the way.

It exists so that request building and encryption stay **out of the model classes**. `Request`
and `Execute` are declarative models — properties, identity members, validation — and they carry
**no** `prepareForJson()` or `importFromObject()` overrides. The wire format is assembled here
instead, by reading those models' accessors directly.

It is intended to be used as a static class (or a free function — see below); it holds no state.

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
  here, so there is one file to change when the protocol changes rather than several models to
  keep agreeing with each other.
- **Keep `Core`'s secrets out of the models** - Request building needs the app id, the debug
  flag, the session id and the encryption key. All of those live on [Core](NewgroundsIO.Core.md).
  A model that reached for them would have to know `Core`'s internals.
- **Encrypt at send time, never at queue time** - Secure components are recorded, not enciphered,
  when they are built or queued. Encryption happens here, during serialization. See
  [Model Generation](Model-Generation.md#encryption-happens-at-send-time-not-at-queue-time).

---

## Where it sits

[Core](NewgroundsIO.Core.md#sendrequesttoexecute-openinbrowser-callback-thisarg) calls this
helper from `sendRequest()`, immediately before JSON-encoding the request:

```
CREATE plainObject AS HttpRequestHelper.buildGatewayRequestObject(requestModel)
CREATE requestString AS JSON_ENCODE(plainObject)
```

Build order: step 6, alongside `Core` — see
[Home → Recommended Build Order](Home.md#recommended-build-order). It depends on the generated
`Request` and `Execute` models, the [object factory](Model-Generation.md#object-factory-pattern),
and — for encryption — [Core](NewgroundsIO.Core.md), with which it is mutually referential, so
build it alongside `Core` rather than strictly before.

---

## Public API

### buildGatewayRequestObject(requestModel)

#### Purpose:
Convert a `Request` model into the plain object/dictionary the gateway expects, ready to be
JSON-encoded.

#### Parameters:
`requestModel`
- **Description**: A `Request` model with its identity fields set (`app_id`, `debug`,
  `session_id`) and its execute payload attached via `setExecute()` or `setExecuteList()`.
- **Type**: `NewgroundsIO.models.objects.Request`
- **Required**

#### Returns:
A plain object/dictionary. Not a JSON string — the caller encodes it.

#### Behavior:
- Start an empty object.
- Apply the **payload inclusion rules** below to populate the top-level fields.
- Attach the execute payload:
  - If `requestModel.executeIsArray()` is true, walk `getExecuteList()` and serialize each entry
    through `buildExecuteObject()`; set `execute` to the resulting array.
  - Otherwise, if `getExecute()` is not null, set `execute` to `buildExecuteObject(getExecute())`.
  - `Request` holds **either** `execute` **or** `executeList`, never both — the setters clear
    each other. Serialize whichever one is set.
- Return the object.

> **The method name is `executeIsArray()`, not `resultIsList()`.** The matching test on
> `Response` is `resultIsList()`. The two genuinely differ, and the inconsistency is baked into
> the reference implementations — match the exact names rather than regularizing them, or shared
> code that probes for one by name will miss the other.

#### Request payload inclusion rules

Emit exactly:

| Field | When to include |
|---|---|
| `app_id` | **Always** |
| `session_id` | Only when not null |
| `debug` | **Only when `true`** — omit entirely when false |
| `echo` | Only when not null |
| `execute` | Always; a single object or an array, matching what was attached |

This is a **payload-size convention, not a functional requirement.** A `null` value and an
absent key reach the same gateway code path for every top-level field. `debug: false` and an
omitted `debug` behave identically; `session_id: null`, omitted, and `""` all produce the same
`code 102`. Follow the table anyway — it is the smaller payload and what every reference library
emits.

> **The real boundary on `session_id` is falsy vs. truthy, not present vs. absent.** The gateway
> checks it with a plain truthy test, so `null`, `""`, `false` and the literal string `"0"` all
> collapse into "no session". A **non-empty but invalid** session_id fails completely
> differently — a top-level error that aborts the whole request, not the per-component
> `code 102` a falsy one produces. A synthetic/test session_id of exactly `"0"` would be
> silently treated as "no session"; real session ids are long hex strings, so this is not a
> practical risk, only one to avoid in test fixtures.

For the full picture of what a real request looks like on the wire, including captured
debug and non-debug payloads, see
[Core → Request payload inclusion rules](NewgroundsIO.Core.md#request-payload-inclusion-rules).

---

### buildExecuteObject(executeModel)

#### Purpose:
Convert one `Execute` wrapper into wire format, encrypting it if the wrapped component is
secure. Internal to the helper — `buildGatewayRequestObject()` is the only caller.

#### Parameters:
`executeModel`
- **Description**: An `Execute` wrapper. Its `component` and `parameters` were already populated
  by `Execute.setComponent()` — `component` is the full dotted path (`"Medal.unlock"`) from the
  component's `objectName`, and `parameters` is the component's own serialized output
  (its `propertyNames` only, never the transport flags).
- **Type**: `NewgroundsIO.models.objects.Execute`
- **Required**

#### Returns:
Either a plain execute object `{ component, parameters }`, or `{ secure: "<encrypted string>" }`.

#### Behavior:
- Build the plain form first: `{ component: executeModel.component, parameters: executeModel.parameters }`.
- If the wrapped component is not null and its `isSecure` is true:
  - If `executeModel.core` is null, **throw** — "Core is required for encrypting secure
    components." A secure component must never be sent in plaintext, and the caller cannot
    recover from this, so failing loudly is correct.
  - Encrypt the **whole plain object** via `executeModel.core.encryptObject(plainExecute)`.
  - Return `{ secure: <encryptedString> }` — no `component`, no `parameters`. Hiding both is the
    entire point of the wrapper.
- Otherwise return the plain form unchanged.

> **Encrypt the plain object as one unit, here, at serialization time.** Not per-field, and not
> when the component was created or queued. `setComponent()` records the component and its
> parameters; anything that changes between queueing and sending must still take effect, which it
> cannot if the `secure` blob was frozen early. See
> [Execute Model](Model-Generation.md#execute-model) and
> [Core → encryptData](NewgroundsIO.Core.md#encryptdatatext) for the byte layout and test
> vectors.

---

## Port variations

The signature above is the canonical one. Two deviations in the reference libraries are both
fine, as long as the *output* object is identical:

- **`buildGatewayRequestObject(requestModel, core)`** — some ports pass `core` explicitly rather
  than reaching it through `executeModel.core`. This is the cleaner shape when your platform's
  encryption is asynchronous (a browser's `crypto.subtle`), because the helper then returns a
  promise/future the send path awaits. The TypeScript port does this.
- **A free function instead of a class** — languages without static classes expose
  `buildGatewayRequestObject` as a module-level function. The AS2 and AS3 ports keep it as a
  `HttpRequestHelper` class with static methods; either is idiomatic.

What must **not** vary: this logic never moves onto `Request` or `Execute` as a serialization
override. See [Model Generation → Where serialization lives](Model-Generation.md#where-serialization-lives).
