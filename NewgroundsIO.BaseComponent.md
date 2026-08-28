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

See the [Model Generation](Model-Generation) guide for more information about creating specific component models.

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

`BaseComponent` sits directly on [BaseObject](NewgroundsIO.BaseObject), and it's the parent of
every generated component model (`Medal.unlock`, `ScoreBoard.postScore`, `App.checkSession`, and
so on). Components are the outgoing half of an API call. This class adds the flags that
[Core](NewgroundsIO.Core) and [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) read at send
time (encryption required, session required, login required, opens a browser window), plus the
preflight check that rejects a component before it ever goes on the wire, using
[Errors](NewgroundsIO.Errors) codes.

Build order: step 3, alongside `BaseResult`. The order between those two doesn't matter. See
[Home: Recommended Build Order](Home#recommended-build-order). It extends `BaseObject` and uses
`Errors`.

---

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseComponent.

### objectName
- **Type**: String
- **Description**: The **full** component path: scope, a period, and method (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per component within the "component" objectType.
- **The full path matters here.** `Execute.setComponent()` copies this string straight into the request payload, as the field the gateway routes on. Return just the method name (`"unlock"`) and you produce a request the server can't dispatch. The failure comes back as a server-side error, rather than as anything your client can point a finger at.
- A component reports its identity through the `objectName` property it overrides, same as every other model. There's no separate accessor for it.

### objectType
- **Type**: String
- **Value**: "component" (always)
- **Description**: Identifies this model as a component type
- **Required**

### propertyNames
- **Type**: Array or List of Strings
- **Description**: The component's own parameters **only**
- **Required**
- **Notes**: **Do not include the standard BaseComponent properties by default.** `isSecure`, `requiresSession`, and `browserTarget` describe how to *send* the component. They aren't parameters the server accepts.
- **Exception, Loader components**: `redirect` is both a transport flag and a real server parameter on `Loader.*`. For those components, include `redirect` in `propertyNames`, so that `redirect:false` gets sent in the `parameters` payload for load-style calls.
- `propertyNames` drives `toObject()`, and a component's `toObject()` output becomes the `parameters` block of the request. List the transport-only flags there and you ship them to the gateway on every call, as parameters it doesn't accept.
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
- **Notes**: That's all it means. Whether anyone is actually signed in is `requiresLogin`'s question.

### requiresLogin
- **Type**: Boolean
- **Description**: If true, a **validated login** is required, not just a session ID.
- **Schema**: `require_login`
- **Default Value**: false
- **Notes**: A guest session has a real session ID that belongs to nobody. It satisfies `requiresSession`, and the gateway still refuses these with `110`.

  **This is not a parameter.** It doesn't mean "pass a user object". That's exactly why the flag is called `require_login` and not `require_user`, since the latter reads like an argument the caller has to supply.

  **Absent means false.** Schemas published before this flag existed don't carry it, so a component only gets gated once the gateway says it should be. **Never derive this from `requiresSession`**, for reasons covered under [getPreflightError()](#getpreflighterror).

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
- **The default is null, not "_blank".** The component doesn't choose its own target. The NGIO wrapper methods supply one at call time, and what they pass is `"_blank"`. Defaulting to a real value here would silently override whatever the caller asked for.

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
- **`Core` calls this before sending**, so a component that has no chance of succeeding gets refused without spending a network round trip
- Return the same code the **gateway** would have returned for that condition. Callers should have no way to tell a local refusal from a server one, other than how fast it arrives
- Every "return a `MISSING_PARAMETER` error" below means an instance of the generated `Error` model (often renamed, to something like `NgioError`), built through [Errors.getError()](NewgroundsIO.Errors#geterrorerrorcode-errormessage-appendmessage). See [BaseObject: getPreflightError()](NewgroundsIO.BaseObject#getpreflighterror)

| Condition | Code |
|---|---|
| `requiresSession` and there is no session id to send | `MISSING_PARAMETER` (102) |
| `requiresLogin` and the session carries no validated login | `LOGIN_REQUIRED` (110) |

#### Behavior:
- Call the parent `getPreflightError()` method
- If it returns an error:
  - Return that error (base validation failed)

- If `requiresSession` is true:
  - Check that `core` is set and not null. If not, return a `MISSING_PARAMETER` error
  - Check that `core.appState` exists and is not null. If not, return a `MISSING_PARAMETER` error
  - Check that `core.appState.session` exists and is not null. If not, return a `MISSING_PARAMETER` error
  - Check that `core.appState.session.id` exists and is not empty or null. If not, return a `MISSING_PARAMETER` error
  - **Stop there.** A session id with no user attached is a guest session, and that satisfies this flag. Whether it's *enough* is `requiresLogin`'s question

- If `requiresLogin` is true:
  - Check that `core` and `core.appState` both exist. If not, return a `LOGIN_REQUIRED` error
  - Check that `core.appState.session` exists and its `user` is not null. If not, return a `LOGIN_REQUIRED` error
  - Check that `core.appState.session.user.id` exists and is not empty or null. If not, return a `LOGIN_REQUIRED` error

- Return null (all validations passed)

Keep those two blocks **independent** rather than nesting the second inside the first. Yes, a
component that needs a login needs a session id by definition, but reading that dependency out of
the schema is the gateway's job, not yours. And if a component ever does carry `require_login`
without `require_session`, "you are not logged in" is still an honest answer.

Name the component in every message. "Missing a required parameter" on its own sends a developer
off to re-read their whole call site, instead of the one line that's actually wrong.

Two of these checks are easy to leave out: **`core.appState`** and **`session.id`**. Both come up
in normal use. App state may not exist yet on a component built before initialization finishes,
and a session object always exists but starts out with a null id... so "session is not null"
doesn't tell you that you have a session.

> **Two flags, because one flag can't answer both questions.**
>
> `require_session` means a session id gets sent. `require_login` means that session is a
> validated login. One flag can't carry both meanings and still be enforceable, which is why
> there are two of them. **It's the schema's job to say which one a component needs, and never
> the client's job to infer one from the other.**
>
> `App.checkSession` needs no login at all. Its entire purpose is to find out whether anyone has
> signed in. Gate it on a validated login and it gets refused for the absence of the exact thing
> it was sent to establish, which means **your library can never sign anyone in.** Read each flag
> as exactly what it says.

---

## Validation

### Component-Specific Validation

When implementing component models that extend BaseComponent, consider these validation rules:

1. **Session Requirements**: If `requiresSession` is true, confirm a valid session exists before execution (the Core execution logic usually handles this for you)
2. **Redirect vs. Standard**: If `redirect` is true, confirm `browserTarget` is set and the component parameters can survive URL encoding
3. **Secure Components**: If `isSecure` is true, confirm `core` is set before calling `toObject()` for server transmission
4. **Required Parameters**: Use the inherited `getPreflightError()`, `hasValidProperties()` and `getValidationErrors()` methods to validate component-specific required parameters

---

## Notes

### Implementation Considerations

- All component models should set `objectType` to "component" in their definition
- Component execution is handled by `core.executeComponent()`, not by the component model itself
- Redirect components should not be executed expecting JSON responses, since they trigger browser navigation instead
- When creating custom component models, `objectName` has to match the server-side component identifier exactly (e.g., "Medal.unlock", not "MedalUnlock")
- Encryption only applies to secure components when `core` has encryption enabled in project settings