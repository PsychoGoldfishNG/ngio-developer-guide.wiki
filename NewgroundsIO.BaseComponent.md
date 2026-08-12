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

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseComponent.

### objectName
- **Type**: String
- **Description**: The **full** component path — scope, a period, and method (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per component within the "component" objectType.
- **The full path is load-bearing.** `Execute.setComponent()` copies this string straight into the request payload as the field the gateway routes on. Returning just the method name (`"unlock"`) produces a request the server cannot dispatch, and the failure comes back as a server-side error rather than anything your client can point at.
- There is no separate accessor for this. A component identifies itself through the same abstract members every model overrides — do not add a component-only method such as `getObjectName()`.

### objectType
- **Type**: String
- **Value**: "component" (always)
- **Description**: Identifies this model as a component type
- **Required**

### propertyNames
- **Type**: Array/List of Strings
- **Description**: The component's own parameters **only**
- **Required**
- **Notes**: **Do not include the standard BaseComponent properties by default.** `isSecure`, `requiresSession`, and `browserTarget` describe how to *send* the component; they are not parameters the server accepts.
- **Exception - Loader components**: `redirect` is both a transport flag and a real server parameter on `Loader.*`. For those components, include `redirect` in `propertyNames` so `redirect:false` is sent in the `parameters` payload for load-style calls.
- `propertyNames` drives `toObject()`, and a component's `toObject()` output becomes the `parameters` block of the request. Listing the transport-only flags there ships them to the gateway on every call, as parameters it does not accept.
- `Medal.unlock` has exactly one entry: `["id"]`.

### requiredProperties
- **Type**: Array/List of Strings
- **Description**: List of property names that must be set for this component to be valid
- **Default Value**: Empty array

### castTypes
- **Type**: Object/Dictionary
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
- **Description**: If true, this component requires an active user session to execute properly. The session ID must be included in the Request object.
- **Default Value**: false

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

### hasValidProperties()

#### Purpose:
Overrides the BaseObject `hasValidProperties()` method to add component-specific validation for session requirements.

#### Parameters:
None.

#### Returns:
`isValid`:
- **Description**: True if all required properties are set with valid values AND session requirements are met, false otherwise
- **Type**: Boolean
- **Required**

#### Notes:
- First validates all inherited required properties via parent method
- Then adds component-specific session validation if `requiresSession` is true
- This prevents components from being executed without required session data

#### Behavior:
- Call the parent `hasValidProperties()` method
- If the parent method returns false:
  - Return false (base validation failed)

- If `requiresSession` is true:
  - Check if `core` is set and not null
  - If `core` is not set, return false
  - Check if `core.appState` exists and is not null
  - If app state is not set, return false
  - Check if `core.appState.session` exists and is not null
  - If session is not set, return false
  - Check if `core.appState.session.id` exists and is not empty/null
  - If the session ID is not set, return false
  - Check if `core.appState.session.user` exists and is not null
  - If user is not set, return false
  - Check if `core.appState.session.user.id` exists and is not empty/null
  - If user ID is not set, return false

- Return true (all validations passed)

Note the two checks that are easy to leave out: **`core.appState`** and **`session.id`**. Both are reachable in normal use — app state may not exist yet on a component built before init completes, and a session object always exists but starts with a null id, so "session is not null" does not imply "we have a session."

---

## Validation

### Component-Specific Validation

When implementing component models that extend BaseComponent, consider these validation rules:

1. **Session Requirements**: If `requiresSession` is true, ensure a valid session exists before execution (this is typically handled by the Core execution logic)
2. **Redirect vs. Standard**: If `redirect` is true, ensure `browserTarget` is set and component parameters are compatible with URL encoding
3. **Secure Components**: If `isSecure` is true, ensure `core` is set before calling `toObject()` for server transmission
4. **Required Parameters**: Use the inherited `hasValidProperties()` and `getValidationErrors()` methods to validate component-specific required parameters

---

## Notes

### Implementation Considerations

- All component models should set `objectType` to "component" in their definition
- Component execution is handled by `core.executeComponent()`, not by the component model itself
- Redirect components should not be executed expecting JSON responses - they trigger browser navigation instead
- When creating custom component models, ensure `objectName` matches the server-side component identifier exactly (e.g., "Medal.unlock", not "MedalUnlock")
- Encryption only applies to secure components when `core` has encryption enabled in project settings