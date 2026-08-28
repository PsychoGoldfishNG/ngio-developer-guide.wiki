# BaseResult

## Namespace:
`NewgroundsIO`

## Overview

The **BaseResult** class extends **BaseObject** and serves as the parent class for all result models in the Newgrounds.io library. Every component has a corresponding result model that extends this class, wrapping the server response data.

As a subclass of BaseObject, all result models have:
- `objectType` set to "result"
- Access to all BaseObject methods (`importFromObject()`, `toObject()`, `castToExpectedType()`, etc.)
- Inherited validation and serialization functionality

This class adds result-specific properties for success/error handling and serves as the container for component-specific response data.

See the [Model Generation](Model-Generation.md) guide for more information about creating specific result models.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **Extends BaseObject** - Inherits all property management and serialization functionality
- **Consistent Results** - Provides standard properties for all component results
- **Error Handling** - Built-in support for component execution errors
- **Response Data Container** - Wraps component-specific response data alongside success/error information

---

## Where it sits

`BaseResult` sits directly on [BaseObject](NewgroundsIO.BaseObject.md) and is the parent of
every generated result model (`Medal.unlockResult`, `ScoreBoard.getBoardsResult`, …) — the
*incoming* half of an API call. It standardises the `success` / `error` pair that
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md), [Core](NewgroundsIO.Core.md) and
[AppState](NewgroundsIO.AppState.md) check when they walk a response, with `error` carried as
an [Errors](NewgroundsIO.Errors.md)-coded `Error` model.

Build order: step 3, alongside `BaseComponent` — order between the two does not matter. See
[Home → Recommended Build Order](Home.md#recommended-build-order). Extends `BaseObject`; uses
`Errors`.

---

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseResult.

### objectName
- **Type**: String
- **Description**: The identifier name of the result, which is **exactly the component path that produced it** (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per result within the "result" objectType.
- **It matches the *component's* `objectName`, and that is deliberate.** A result and the component that produced it share one identifier string on purpose: the gateway echoes the component path back with every result, [Core](NewgroundsIO.Core.md) splits that string to build the matching result model, and [AppState](NewgroundsIO.AppState.md) dispatches on it to pick which cached value to update. The string is what ties an outgoing call to the answer that comes back.
- **It does not match the class name.** The generated result class carries a `Result` suffix — `unlockResult`, not `unlock` — purely so it does not collide with the `unlock` *component* class sitting in the same namespace. That suffix belongs to the class and its file, not to the model's identity. Use whatever class name your language needs to keep the two apart; `objectName` still returns the bare `"Medal.unlock"`.
- **Why this matters:** `AppState.setValueFromResult()` dispatches on this string to decide which cached state a result updates. Return the suffixed class name here and every branch silently stops matching — no error, the app just quietly never updates its medals, scoreboards or save slots.

### objectType
- **Type**: String
- **Value**: "result" (always)
- **Description**: Identifies this model as a result type
- **Required**

### propertyNames
- **Type**: Array or List of Strings
- **Description**: The result-specific properties **only**
- **Required**
- **Notes**: **Do not include `success` or `error`.** They are transport control fields, not payload.
- `propertyNames` drives `toObject()`. Listing them there round-trips them back into serialized output, as though the client were reporting its own success back to the server.
- Leaving them off costs nothing, because neither is imported through `propertyNames`: `success` is handled by the `importFromObject` override on this class, and `error` by a dedicated branch on BaseObject.

### requiredProperties
- **Type**: Array or List of Strings
- **Description**: An array or list of property names that must be set for this result to be valid
- **Default Value**: Empty array or list
- **Notes**: **Usually empty — and specifically, do not put `success` here.**
- `requiredProperties` describes what must be filled in before something can be **sent**. Results are received, never sent, so there is nothing to gate.
- Requiring `success` is actively harmful: it defaults to false, so `hasValidProperties()` returns false for every freshly constructed result *and* for every genuine failure result — exactly the ones you most need to inspect.

### castTypes
- **Type**: Object or Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Object and array-of-object properties only. JSON delivers primitives correctly typed, so they need no entry. `error` is not listed here either — see below.

### core
- **Type**: `NewgroundsIO.Core`
- **Description**: Reference to the core object instance
- **Default Value**: null
- **Notes**: May be needed for advanced result processing.

---

## A worked example

`Medal.unlock` returns a result whose class is `unlockResult`. Its five identity members are, in full:

| Member | Value |
|---|---|
| `objectName` | `"Medal.unlock"` |
| `objectType` | `"result"` |
| `propertyNames` | `["medal", "medal_score"]` |
| `requiredProperties` | `[]` |
| `castTypes` | `{ "medal": "Medal" }` |

Note what is absent: no `success`, no `error`, no `Result` suffix, and no cast entry for the numeric `medal_score`.

---

## Properties
These properties are common to all result models.

### success
- **Type**: Boolean
- **Description**: Indicates whether the associated component executed successfully
- **Default Value**: false (initial value before server response)
- **Notes**: 
  - If true, the component executed without errors and result data should be available
  - If false, the `error` property should contain error details
  - Some components may return `success=true` with limited data if partial success occurred
  - This value is always set by the server response; the default is only used during initialization
  - **`importFromObject()` resets this to `false` when the payload has no `success` key**, rather than leaving whatever the instance previously held. This follows [BaseObject](NewgroundsIO.BaseObject.md)'s "full replace, not a patch" contract — a second import on a reused instance must not keep a stale `success` from the first one.

### error
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Description**: Contains error information if the component execution failed
- **Default Value**: null
- **Notes**: 
  - Should only be present when `success` is false
  - This is a full Error model instance with properties like `code` and `message`, not a plain object
  - **Not** populated through `castTypes`. `error` is inherited from BaseObject rather than declared per-model, so it is handled by a dedicated branch at the end of `importFromObject()` that builds the Error model through the object factory. Do not add it to your `castTypes` map.
  - May be null even when `success` is false if error details are unavailable from the server — so treat a false `success` as the failure signal and `error` as optional detail, never the reverse

---

## Result Data Properties

### Component-Specific Properties

Each result model that extends BaseResult will define additional properties specific to its component's response data. For example:

- **Medal.unlock result**: May include `medal` (the unlocked medal object) and `medal_score` (updated score)
- **App.checkSession result**: May include `session` (the session object)
- **ScoreBoard.getScores result**: May include `scores` (an array or list of score objects), `user` (user object), etc.

These properties should be defined in the individual result model documentation and included in `propertyNames`.

---

## Validation

### Result-Specific Validation

`hasValidProperties()` is about whether a model is complete enough to **send**. Results are only ever received, so for most result models there is nothing to validate and `requiredProperties` stays empty.

That is a deliberate choice, not an oversight. Do not repurpose the validation machinery to express "the server replied sensibly":

1. **Do not put `success` in `requiredProperties`.** It defaults to false, so validation would fail on every result before the server fills it in, and on every genuine failure result afterwards.
2. **Do not require `error` when `success` is false.** The server may legitimately report failure without error detail.
3. **Check `success` directly instead.** It is a plain boolean read; it does not need a validation pass wrapped around it.

**How to tell whether a component actually worked:** check the response succeeded, *then* check the result's `success`. A rejected component comes back inside a **successful** response — the request reached the server and was answered, and the failure is reported one level down. Trusting the outer flag alone reports every rejected component as a success.

---

## Notes

### Implementation Considerations

- All result models should set `objectType` to "result" in their definition
- Result models are typically populated by `core.executeComponent()` after receiving the server response
- The `objectName` for a result should match its corresponding component (e.g., component "Medal.unlock" → result "Medal.unlock")
- When creating custom result models, include all potential response properties from the server in `propertyNames` — but still not `success` or `error`
- Check `success` directly rather than routing result data through `hasValidProperties()`; see the Validation section above for why
- Results are created and populated automatically - developers typically only read from them, not create them manually
- Consider treating result objects as read-only after population to avoid unexpected behavior
- If you need to modify result data, create a new object or use `toObject()` to get a mutable copy
