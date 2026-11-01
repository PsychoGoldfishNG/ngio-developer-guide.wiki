# HttpResponseHelper

## Namespace:
`NewgroundsIO`

## Overview

**HttpResponseHelper** turns a raw, decoded gateway reply into a populated `Response` model:
the response's own fields, one fully-typed result model per component in the reply, and a
sync into [AppState](NewgroundsIO.AppState) so cached medals, scoreboards and save slots stay
current.

It exists because that job **cannot** live in an `importFromObject()` override on `Response`.
The work is four steps in a fixed order, and two of them have to run outside the base import:
one before it, one after. A single override hook can't wrap the base import on both sides, so
the sequencing belongs in a separate helper.

That's why `Response` has no `importFromObject()` override. It has no `prepareForJson()`
override either. Its one serialization concern, emitting `result` in the right shape, is
handled by a `toObject()` override on the model itself (see
[Response Model](Model-Generation#response-model)).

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
- **One place for response parsing** - The mirror of [HttpRequestHelper](NewgroundsIO.HttpRequestHelper).
  Everything that reads the wire format on the response side lives here.
- **Typed results, never raw dictionaries** - Every entry in `jsonObject.result` becomes a
  concrete result model (a `Medal.unlockResult`, a `ScoreBoard.getScoresResult`), built through
  the [object factory](Model-Generation#object-factory-pattern).
- **Keep the cache in sync automatically** - Pushing every typed result through
  `appState.setValueFromResult()` is *the* "automatic updates" mechanism. It is not a model
  override; it happens here.

---

## Where it sits

[Core](NewgroundsIO.Core#sendrequesttoexecute-openinbrowser-callback-thisarg) calls this
helper from its HTTP-response handler, once the reply has been confirmed as a 2xx and decoded to
`jsonObject`:

```
CREATE responseModel AS ObjectFactory.CreateObject("Response", null, core)
...
TRY
    HttpResponseHelper.importResponseObject(responseModel, jsonObject, sentSessionId)
CATCH importError
    SET responseModel.error TO Errors.getError(Errors.INVALID_RESPONSE, "Error importing response data")
END TRY
```

`sentSessionId` is the session id the request went out with, which `Core` reads while it builds
the request. See [Core: sendRequest](NewgroundsIO.Core#sendrequesttoexecute-openinbrowser-callback-thisarg).

HTTP-status handling and JSON decoding both happen in `Core` **before** this helper is called.
See [Core: Turning an HTTP status into an error](NewgroundsIO.Core#turning-an-http-status-into-an-error)
and [Core: Decoding requirements](NewgroundsIO.Core#decoding-requirements). This helper only ever
runs on an already-decoded object.

Build order: step 6, alongside `Core`. See
[Home: Recommended Build Order](Home#recommended-build-order). It depends on the generated
`Response` model, every generated result model, the
[object factory](Model-Generation#object-factory-pattern), [Errors](NewgroundsIO.Errors),
and [AppState](NewgroundsIO.AppState). Core also depends on it, so the two get built together
rather than one strictly before the other.

---

## Public API

### importResponseObject(responseModel, jsonObject, sentSessionId)

#### Purpose:
Populate `responseModel` in place from the gateway's decoded reply.

#### Parameters:
`responseModel`
- **Description**: An empty `Response` instance, already constructed with its `core` set.
- **Type**: `NewgroundsIO.models.objects.Response`
- **Required**

`jsonObject`
- **Description**: The gateway's reply, already decoded from JSON into a plain object or dictionary.
- **Type**: Object or Dictionary
- **Required**

`sentSessionId`
- **Description**: The session id the request carried, or null if it carried none. Used in step 3 to keep a late session result out of the cache.
- **Type**: String or null
- **Required**

#### Returns:
Nothing. `responseModel` is mutated.

#### Behavior: the four steps, in this order

The order matters. Each step sets up something the next one needs.

**Step 1: Pull `result` out of `jsonObject` before anything else touches it.**
The base import (step 2) walks `responseModel`'s declared properties and casts each one by its
declared type. `result` is not a declared property with a known type, so if it's still there
when the base import runs, the importer tries to cast data it has no way to type. Remove it now,
hold onto it, and handle it in step 3.

**Step 2: Base-import what's left of `jsonObject` onto `responseModel`.**
This sets `responseModel.success`, `.error`, `.app_id`, `.api_version` and so on directly from
the matching JSON fields, and casts `error` into a real `Error` model, which step 4 depends on.

**Step 3: Turn each pulled-out entry into a typed model and attach it.**
The gateway returns either one result object or an array or list of them, mirroring whether the
request carried one execute or several. Create an empty array or list to hold the models you
build. Then, for each entry:

1. Read the entry's component name (e.g. `"Medal.unlock"`). Skip the entry if it has no
   `component` or no `data` key.
2. Split the name on its **first** `.` into scope and method. Reject a name with no dot, or with
   nothing on either side of it.
3. Ask the object factory for the matching result model:
   `ObjectFactory.CreateResult(scope, method, entry.data, core)`. Pass the entry's **`data`
   object**, not the entry itself. There's a reason for that, covered just below.
4. An unrecognized component name yields `null` from the factory. **Skip that one entry** rather
   than failing the whole response. If the gateway gains a component your build predates, it
   shouldn't break every other result in the batch.
5. Push the built model through `appState.setValueFromResult()`, but only when `core` and
   `core.appState` are both set, and `appState.isStaleSessionResult(model, sentSessionId)` is
   false. Skip this and cached medals, scoreboards and save slots silently stop updating: every
   call still succeeds, but every cached value goes stale.

   The stale check only ever catches a result for a session the app no longer holds, for example a
   check or a medal unlock that was still in flight when the player signed out. Caching a session
   result would put the old session back, and caching a medal or save slot result would show the
   old player's data to the new one. The model is still built and attached as usual, so the
   caller sees it.
   See [AppState: isStaleSessionResult](NewgroundsIO.AppState#isstalesessionresultresultobject-sentsessionid).
6. Append the built model to the array or list you created at the top of this step.

Then attach it **once, not per entry**, matching the shape `jsonObject.result` arrived in:
- If it was an array or list, call `responseModel.setResultList(list)` a single time with what
  you built.
- If it was a single object, call `responseModel.setResult(model)` with that one model (there is
  only one).

> **Why `data`, and not the entry itself.** A wire `Result` entry carries two *different*
> success/error signals, nested inside each other:
> ```json
> {"component": "Medal.unlock", "success": ..., "error": ...,
>  "data": {"success": ..., "error": ..., "medal": {...}}}
> ```
> The **outer** pair describes whether the request envelope was well-formed, and on real traffic
> those two are normally absent entirely. The **actual outcome of the component call** lives one
> level down, in `data.success` and `data.error`. Import `data` on its own. Merge or overwrite it
> with the outer pair and a real `data.success: false` gets stomped by the usually-absent outer
> value, so every result ends up reporting `success: false` no matter what actually happened.

**Step 4: Fill in missing result errors from `responseModel.error`.**
If `responseModel.error` is set, walk every attached result, and for any whose own `error` is
null, copy `responseModel.error` onto it. This **must** run after step 2, so that what gets copied
is the typed `Error` model the base import built, and not the raw decoded object or dictionary.

> **Why this step exists.** A transport-level failure sets an error on the *response*, but leaves
> each *result*'s `error` empty. Most callers check the result for the outcome, because that's
> where component-level success and failure actually live. Without this step, a failed call looks
> to them like it quietly succeeded with nothing to report.

#### On failure

If the import fails partway through any step, set `responseModel.error` to
`Errors.getError(Errors.INVALID_RESPONSE)` rather than leaving a half-populated model behind.
`Core` wraps the call in a try/catch that does exactly this.

---

## Relationship to the three failure layers

This helper is what makes the [three-layer failure check](NGIO#reading-a-components-outcome-the-three-failure-layers)
work downstream. After it runs:

- **Transport and envelope** failures are on `responseModel.error`, and thanks to step 4, copied
  onto each result as well.
- **Component** failures are on each result's own `success` and `error`, imported from `data`.

A synthesized local refusal from
[Core: Refusing a component before it is sent](NewgroundsIO.Core#refusing-a-component-before-it-is-sent)
is built to be indistinguishable from what this helper produces for a server refusal, so callers
only need one code path.

---

## Port variations

The signature above is the canonical one. Deviations are fine, as long as the resulting
`Response` is identical:

- **`importResponseObject(jsonObject, core, sentSessionId)` returning a `Response`** - Construct
  the `Response` internally and return it, rather than taking an empty one to fill. The four-step
  order is unchanged.
- **A free function instead of a class** - Languages without static classes can expose
  `importResponseObject` as a module-level function. Languages with static classes keep it as an
  `HttpResponseHelper` class with static methods.
- **Where `setValueFromResult()` is called** - Inside the per-entry loop, as written above, or in
  a single pass over the attached results afterward. Either works, but the per-entry form is
  simpler to follow.

What must **not** vary: this never becomes an `importFromObject()` override on `Response`, and
step 1 always runs before the base import while step 4 always runs after it. See
[Model Generation: Where serialization lives](Model-Generation#where-serialization-lives).
