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

See the [Model Generation](Model-Generation) guide for more information about creating specific result models.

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

`BaseResult` sits directly on [BaseObject](NewgroundsIO.BaseObject), and it's the parent of
every generated result model (`Medal.unlockResult`, `ScoreBoard.getBoardsResult`, and so on).
Where components are the outgoing half of an API call, results are the incoming half. This class
standardizes the `success` and `error` pair that
[HttpResponseHelper](NewgroundsIO.HttpResponseHelper), [Core](NewgroundsIO.Core), and
[AppState](NewgroundsIO.AppState) all check when they walk a response, with `error` carried as
an `Error` model coded by [Errors](NewgroundsIO.Errors).

Build order: step 3, alongside `BaseComponent`. The order between those two doesn't matter. See
[Home: Recommended Build Order](Home#recommended-build-order). It extends `BaseObject` and uses
`Errors`.

---

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseResult.

### objectName
- **Type**: String
- **Description**: The identifier name of the result, which is **exactly the component path that produced it** (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per result within the "result" objectType.
- **It matches the *component's* `objectName`, and that's deliberate.** A result and the component that produced it share one identifier string on purpose. The gateway echoes the component path back with every result, [Core](NewgroundsIO.Core) splits that string to build the matching result model, and [AppState](NewgroundsIO.AppState) dispatches on it to pick which cached value to update. That string is what ties an outgoing call to the answer that comes back.
- **It does not match the class name.** The generated result class carries a `Result` suffix (`unlockResult`, not `unlock`) purely so it doesn't collide with the `unlock` *component* class sitting in the same namespace. That suffix belongs to the class and its file, not to the model's identity. Use whatever class name your language needs to keep the two apart... `objectName` still returns the bare `"Medal.unlock"`.
- **Getting this wrong fails quietly.** `AppState.setValueFromResult()` dispatches on this string to decide which cached state a result updates. Return the suffixed class name here and every branch stops matching. There's no error, and nothing looks broken. The app just never updates its medals, scoreboards, or save slots.

### objectType
- **Type**: String
- **Value**: "result" (always)
- **Description**: Identifies this model as a result type
- **Required**

### propertyNames
- **Type**: Array or List of Strings
- **Description**: The result-specific properties **only**
- **Required**
- **Notes**: **Do not include `success` or `error`.** They're transport control fields, not payload.
- `propertyNames` drives `toObject()`. List those two there and they get round-tripped back into serialized output, as though the client were reporting its own success back to the server.
- Leaving them off costs you nothing, because neither one is imported through `propertyNames` anyway. `success` is handled by the `importFromObject` override on this class, and `error` by a dedicated branch on BaseObject.

### requiredProperties
- **Type**: Array or List of Strings
- **Description**: An array or list of property names that must be set for this result to be valid
- **Default Value**: Empty array or list
- **Notes**: **Usually empty. In particular, do not put `success` here.**
- `requiredProperties` describes what has to be filled in before something can be **sent**. Results are received, never sent, so there's nothing to gate.
- Requiring `success` actively breaks things. It defaults to false, so `hasValidProperties()` would return false for every freshly constructed result, *and* for every genuine failure result... which are exactly the ones you most need to look at.

### castTypes
- **Type**: Object or Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Object and array-of-object properties only. JSON delivers primitives already correctly typed, so those need no entry. `error` doesn't get listed here either, for reasons covered below.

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

Note what's missing: no `success`, no `error`, no `Result` suffix, and no cast entry for the numeric `medal_score`.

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
  - **`importFromObject()` resets this to `false` when the payload has no `success` key**, rather than leaving whatever the instance was already holding. That follows [BaseObject](NewgroundsIO.BaseObject)'s "full replace, not a patch" contract: if an instance gets reused, a second import must not carry over a stale `success` from the first one.

### error
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Description**: Contains error information if the component execution failed
- **Default Value**: null
- **Notes**: 
  - Should only be present when `success` is false
  - This is a full Error model instance with properties like `code` and `message`, not a plain object
  - **Not** populated through `castTypes`. `error` is inherited from BaseObject rather than declared per-model, so it's handled by a dedicated branch at the end of `importFromObject()` that builds the Error model through the object factory. Don't add it to your `castTypes` map.
  - Can be null even when `success` is false, if the server had no error details to give. So treat a false `success` as the failure signal, and `error` as optional detail on top of it. Never the other way around.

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

`hasValidProperties()` asks whether a model is complete enough to **send**. Results are only ever received, so for most result models there's nothing to validate, and `requiredProperties` stays empty.

That's a deliberate choice, not an oversight. Don't repurpose the validation machinery to mean "the server replied sensibly":

1. **Do not put `success` in `requiredProperties`.** It defaults to false, so validation would fail on every result before the server fills it in, and on every genuine failure result afterwards.
2. **Do not require `error` when `success` is false.** The server can legitimately report a failure without any error detail attached.
3. **Check `success` directly instead.** It's a plain boolean read, and it doesn't need a validation pass wrapped around it.

**How to tell whether a component actually worked:** check that the response succeeded, *then* check the result's own `success`. A rejected component comes back inside a **successful** response, because the request did reach the server and did get answered. The failure is reported one level down. Trust the outer flag on its own and every rejected component looks like a success.

---

## Notes

### Implementation Considerations

- All result models should set `objectType` to "result" in their definition
- Result models are typically populated by `core.executeComponent()` after receiving the server response
- The `objectName` for a result should match its corresponding component (component "Medal.unlock" gives you result "Medal.unlock")
- When creating custom result models, include all potential response properties from the server in `propertyNames`, but still not `success` or `error`
- Check `success` directly rather than routing result data through `hasValidProperties()`; see the Validation section above for why
- Results are created and populated automatically - developers typically only read from them, not create them manually
- Consider treating result objects as read-only after population to avoid unexpected behavior
- If you need to modify result data, create a new object or use `toObject()` to get a mutable copy
