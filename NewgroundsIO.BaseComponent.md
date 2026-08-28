# BaseComponent

## Namespace:
`NewgroundsIO`

## Overview

The **BaseComponent** class extends **BaseObject** and serves as the parent class for all component models in the Newgrounds.io library. Every server component (e.g., `Medal.unlock`, `ScoreBoard.postScore`) has a corresponding model that extends this class.

As a subclass of BaseObject, all component models have:
- `objectType` set to "component"
- Access to all BaseObject methods (`importFromObject()`, `toObject()`, `castToExpectedType()`, etc.)
- Inherited validation and serialization functionality

This class adds component-specific properties and overrides methods for security and redirect handling.

See the [Model Generation](Model-Generation.md) guide for more information about creating specific component models.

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
- **Security Handling** - Identifies which components require encryption
- **Session Management** - Indicates which components require user sessions
- **Redirect Support** - Identifies components that open in new browser windows

---

## Where it sits

`BaseComponent` sits directly on [BaseObject](NewgroundsIO.BaseObject.md) and is the parent of
every generated component model (`Medal.unlock`, `ScoreBoard.postScore`, `App.checkSession`, …)
— the *outgoing* half of an API call. It adds the flags [Core](NewgroundsIO.Core.md) and
[HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) read at send time (encryption required,
session required, login required, opens a browser window) and the preflight check that rejects
a component before it goes on the wire, using [Errors](NewgroundsIO.Errors.md) codes.

Build order: step 3, alongside `BaseResult` — order between the two does not matter. See
[Home → Recommended Build Order](Home.md#recommended-build-order). Extends `BaseObject`; uses
`Errors`.

---

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseComponent.

### objectName
- **Type**: String
- **Description**: The **full** component path — scope, a period, and method (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per component within the "component" objectType.
- **The full path is load-bearing.** `Execute.setComponent()` copies this string straight into the request payload as the field the gateway routes on. Returning just the method name (`"unlock"`) produces a request the server cannot dispatch, and the failure comes back as a server-side error rather than anything your client can point at.
- A component reports its identity through the `objectName` property it overrides, the same as every other model. There is no separate accessor.

### objectType
- **Type**: String
- **Value**: "component" (always)
- **Description**: Identifies this model as a component type
- **Required**

### propertyNames
- **Type**: Array or List of Strings
- **Description**: The component's own parameters **only**
- **Required**
- **Notes**: **Do not include the standard BaseComponent properties by default.** `isSecure`, `requiresSession`, and `browserTarget` describe how to *send* the component; they are not parameters the server accepts.
- **Exception - Loader components**: `redirect` is both a transport flag and a real server parameter on `Loader.*`. For those components, include `redirect` in `propertyNames` so `redirect:false` is sent in the `parameters` payload for load-style calls.
- `propertyNames` drives `toObject()`, and a component's `toObject()` output becomes the `parameters` block of the request. Listing the transport-only flags there ships them to the gateway on every call, as parameters it does not accept.
- `Medal.unlock` has exactly one entry: `["id"]`.

### requiredProperties
- **Type**: Array or List of Strings
- **Description**: An array or list of property names that must be set for this component to be valid
- **Default Value**: Empty array or list

### castTypes
- **Type**: Object or Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Some languages can derive types automatically.

### core
- **Type**: `NewgroundsIO.Core`
- **Description**: Reference to the core object instance
- **Default Value**: null
- **Notes**: Required for encryption and execution functionality.

---

## Properties
These properties are common to all component models.

### isSecure
- **Type**: Boolean
- **Description**: If true, this component must be encrypted when sent to the server (if encryption is enabled in your project settings).
- **Default Value**: false
- **Notes**: Used by the Execute object to determine if encryption is needed.

### requiresSession
- **Type**: Boolean
- **Description**: If true, a **session ID must be included in the Request object** for this component.
- **Schema**: `require_session`
- **Default Value**: false
- **Notes**: It means literally that, and nothing more. Whether anyone is signed in is `requiresLogin`'s question.

### requiresLogin
- **Type**: Boolean
- **Description**: If true, a **validated login** is required — not merely a session ID.
- **Schema**: `require_login`
- **Default Value**: false
- **Notes**: A guest session has a real session ID belonging to nobody. It satisfies `requiresSession`, and the gateway still refuses these with `110`.

  **This is not a parameter.** It does not mean "pass a user object" — which is precisely why the flag is `require_login` rather than `require_user`: the latter reads like an argument the caller has to supply.

  **Absent means false.** Schemas published before this flag existed do not carry it, so a component is only gated once the gateway says it should be. **Never derive this from `requiresSession`** — see [getPreflightError()](#getpreflighterror).

### redirect
- **Type**: Boolean
- **Description**: If true, this component is meant to be loaded in a new browser window and redirects to a web URL instead of returning JSON data.
- **Default Value**: false
- **Notes**: Redirect components do not return server responses and should be handled differently from standard API calls.

### browserTarget
- **Type**: String or null
- **Description**: The browser window target name used when launching redirect components
- **Default Value**: **null**
- **Notes**: Only used when `redirect` is true. Common values include "_blank" (new tab/window), "_self" (same window), "_parent", or a custom window name.
- **The default is null, not "_blank".** The component does not choose its own target — the NGIO wrapper methods supply one at call time, and they pass `"_blank"`. Defaulting to a real value here would silently override whatever the caller asked for.

---

## Overridden Methods

### getPreflightError()

#### Purpose:
Overrides the BaseObject `getPreflightError()` method to add component-specific validation for session requirements. `hasValidProperties()` is inherited unchanged and derives its boolean from this.

#### Parameters:
None.

#### Returns:
`error`:
- **Description**: An error describing the first problem found, or null if the component is valid
- **Type**: `NewgroundsIO.models.objects.Error` or null

#### Notes:
- First validates all inherited required properties via the parent method
- Then adds the two component-specific checks, `requiresSession` and `requiresLogin`
- **`Core` calls this before sending**, so a component that cannot possibly succeed is refused without spending a network round trip
- Return the code the **gateway** would have returned for the same condition, so callers cannot tell a local refusal from a server one except by how fast it arrives
- Every "return a `MISSING_PARAMETER` error" below means an instance of the generated `Error` model (often renamed, e.g. `NgioError`), built through [Errors.getError()](NewgroundsIO.Errors.md#geterrorerrorcode-errormessage-appendmessage) — see [BaseObject → getPreflightError()](NewgroundsIO.BaseObject.md#getpreflighterror)

| Condition | Code |
|---|---|
| `requiresSession` and there is no session id to send | `MISSING_PARAMETER` (102) |
| `requiresLogin` and the session carries no validated login | `LOGIN_REQUIRED` (110) |

#### Behavior:
- Call the parent `getPreflightError()` method
- If it returns an error:
  - Return that error (base validation failed)

- If `requiresSession` is true:
  - Check if `core` is set and not null — if not, return a `MISSING_PARAMETER` error
  - Check if `core.appState` exists and is not null — if not, return a `MISSING_PARAMETER` error
  - Check if `core.appState.session` exists and is not null — if not, return a `MISSING_PARAMETER` error
  - Check if `core.appState.session.id` exists and is not empty/null — if not, return a `MISSING_PARAMETER` error
  - **Stop there.** A session id with no user attached is a guest session, which satisfies this flag. Whether it is *enough* is `requiresLogin`'s question

- If `requiresLogin` is true:
  - Check if `core` and `core.appState` exist — if not, return a `LOGIN_REQUIRED` error
  - Check if `core.appState.session` exists and its `user` is not null — if not, return a `LOGIN_REQUIRED` error
  - Check if `core.appState.session.user.id` exists and is not empty/null — if not, return a `LOGIN_REQUIRED` error

- Return null (all validations passed)

Keep the two blocks **independent** rather than nesting the second inside the first. A component
needing a login needs a session id by definition, but reading that dependency out of the schema is
the gateway's job — and if a component ever carries `require_login` without `require_session`, "you
are not logged in" is still the honest answer.

Name the component in every message. "Missing a required parameter" on its own sends a developer
reading their whole call site rather than the one line that is wrong.

Note the two checks that are easy to leave out: **`core.appState`** and **`session.id`**. Both are reachable in normal use — app state may not exist yet on a component built before init completes, and a session object always exists but starts with a null id, so "session is not null" does not imply "we have a session."

> ### ⚠️ Two flags, because one cannot answer both questions
>
> `require_session` means a session id is sent. `require_login` means that session is a validated
> login. A single flag cannot carry both meanings and still be enforceable, which is why there are
> two — **it is the schema's job to say which one a component needs, never the client's to infer
> one from the other.**
>
> `App.checkSession` needs no login at all — its entire purpose is to discover whether anyone has
> signed in. Gate it on a validated login and it is refused for the absence of exactly the thing it
> was sent to establish, so **your library can never sign anyone in.** Read each flag as exactly
> what it says.

---

## Validation

### Component-Specific Validation

When implementing component models that extend BaseComponent, consider these validation rules:

1. **Session Requirements**: If `requiresSession` is true, ensure a valid session exists before execution (this is typically handled by the Core execution logic)
2. **Redirect vs. Standard**: If `redirect` is true, ensure `browserTarget` is set and component parameters are compatible with URL encoding
3. **Secure Components**: If `isSecure` is true, ensure `core` is set before calling `toObject()` for server transmission
4. **Required Parameters**: Use the inherited `getPreflightError()`, `hasValidProperties()` and `getValidationErrors()` methods to validate component-specific required parameters

---

## Notes

### Implementation Considerations

- All component models should set `objectType` to "component" in their definition
- Component execution is handled by `core.executeComponent()`, not by the component model itself
- Redirect components should not be executed expecting JSON responses - they trigger browser navigation instead
- When creating custom component models, ensure `objectName` matches the server-side component identifier exactly (e.g., "Medal.unlock", not "MedalUnlock")
- Encryption only applies to secure components when `core` has encryption enabled in project settings