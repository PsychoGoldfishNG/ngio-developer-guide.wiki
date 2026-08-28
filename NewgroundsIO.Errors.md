# Errors

## Namespace:
`NewgroundsIO`

## Overview

The **Errors** class is a simple interface for generating `NewgroundsIO.models.objects.Error` object instances, and provides a list of known error codes and related messages.

It is intended to be used as a static class with globally accessible constants and methods.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **Simplified Error Generation** - This object can determine an error message based on a provided code, and provides a handy list of known error values.

---

## Where it sits

`Errors` is the floor of the library: a static table of error-code constants, plus `getError()`,
which stamps out an `Error` model through the
[object factory](Model-Generation#object-factory-pattern). It depends on nothing else in the
library, and everything else depends on it. The base classes reach for it on validation and
session failures, [Core](NewgroundsIO.Core) on transport and encryption failures, and
[AppState](NewgroundsIO.AppState) and [HttpResponseHelper](NewgroundsIO.HttpResponseHelper) on
component failures.

Build order: step 1, ahead of everything else. See
[Home: Recommended Build Order](Home#recommended-build-order). `getError()` can't actually mint
a model until the generated models exist at step 4, but nothing stops you from writing the class
first, and every class after it needs these codes.

---

## Constants 
These are set once and never change.

### UNKNOWN
- **Description**: This code is used when the source of an error is unknown.
- **Type**: Number
- **Value**: 0

These codes refer to errors that occur when executing requests on the **Newgrounds.io** server:

### MISSING_REQUEST
- **Description**: This code is used when a **Request** object is missing or empty.
- **Type**: Number
- **Value**: 100

### INVALID_REQUEST
- **Description**: This code is used when a **Request** object isn't formed correctly.
- **Type**: Number
- **Value**: 101

### MISSING_PARAMETER
- **Description**: This code is used when a model is missing a required parameter.
- **Type**: Number
- **Value**: 102

### INVALID_PARAMETER
- **Description**: This code is used when a model has an invalid parameter.
- **Type**: Number
- **Value**: 103

### EXPIRED_SESSION
- **Description**: This code is used when a user session has expired on the server.
- **Type**: Number
- **Value**: 104

### MAX_COMPONENTS_EXCEEDED
- **Description**: This code is used when too many components are executed in a single request.
- **Type**: Number
- **Value**: 107

### MEMORY_EXCEEDED
- **Description**: This code is used when a request exceeds the maximum memory allowed by the server.
- **Type**: Number
- **Value**: 108

### TIMED_OUT
- **Description**: This code is used when a request fails to complete in a reasonable time.
- **Type**: Number
- **Value**: 109

### LOGIN_REQUIRED
- **Description**: This code is used when a component that requires a user login is executed without a valid user session.
- **Type**: Number
- **Value**: 110

### CANCELLED_SESSION
- **Description**: This code is used when a user cancels their client session on the server.
- **Type**: Number
- **Value**: 111

### INVALID_APP_ID
- **Description**: This code is used when a request is made with an invalid App ID.
- **Type**: Number
- **Value**: 200

### INVALID_ENCRYPTION
- **Description**: This code is used when a secure component cannot be decrypted by the server.
- **Type**: Number
- **Value**: 201

### INVALID_MEDAL_ID
- **Description**: This code is used when attempting to unlock a **Medal** not associated with the App ID.
- **Type**: Number
- **Value**: 202

### INVALID_SCOREBOARD_ID
- **Description**: This code is used when attempting to access a **ScoreBoard** not associated with the App ID.
- **Type**: Number
- **Value**: 203

### INVALID_SAVESLOT_ID
- **Description**: This code is used when attempting to use a **SaveSlot** not associated with the App ID.
- **Type**: Number
- **Value**: 204

The following codes are associated with bad HTTP requests, or server outages.

### BAD_REQUEST
- **Description**: This code is used when the server can't process a request because of a client error.
- **Type**: Number
- **Value**: 400

### USER_FORBIDDEN
- **Description**: This code is used when an end-user has been blocked from accessing the server (typically because they spammed the host and triggered DDOS protection)
- **Type**: Number
- **Value**: 403

### NOT_FOUND
- **Description**: This code is used when the request is sent to an endpoint that doesn't exist.
- **Type**: Number
- **Value**: 404

### TOO_MANY_REQUESTS
- **Description**: This code may be triggered if you have just sent one too many requests to the server and are now being blocked.
- **Type**: Number
- **Value**: 429

### SERVER_ERROR
- **Description**: This code is used when something on the server has crashed (usually a bug in the server code).
- **Type**: Number
- **Value**: 500

### SERVER_UNAVAILABLE
- **Description**: This code is used when the server is down (typically for maintenance).
- **Type**: Number
- **Value**: 503

### GATEWAY_TIMEOUT
- **Description**: This code is used when the server is completely unreachable.
- **Type**: Number
- **Value**: 504

### INVALID_RESPONSE
- **Description**: This code is used when no usable response was obtained. Either the reply couldn't be turned into one (malformed JSON, a payload missing its result, an import that failed partway), or **no reply arrived at all and the platform gave you no HTTP status to explain why**.
- **Type**: Number
- **Value**: 505
- **Notes**:
  - This is the one code in this list your **client** raises, rather than the server. Use it anywhere response parsing gives up, so callers get a real error object instead of a null or a half-built model. Without it, a mangled response looks exactly like a component that legitimately returned nothing.
  - Prefer this over reaching for `SERVER_ERROR` (500) when a request fails and no status was reported. A missing status usually means the request never reached a server at all (offline, DNS, a blocked domain), so calling it a server fault tells the player to contact support about their own network. Report a real status when the platform gives you one, and this when it doesn't.

---

## Static Read-only Properties:
These are properties that can be read globally, by any script, without creating an object first. They cannot be modified.

### `errorMessages`
- **Description**: A map of error messages keyed by matching error codes.
- **Type**: Object or Dictionary
- **Notes**: 
  - Used internally by `getDefaultMessage()` to retrieve messages
  - **Keys are the numeric error codes** (`0`, `100`, `101`), not the constant names. `getDefaultMessage()` gets called with a code, so a code is what it has to look up.
  - Values are user-friendly error message strings
  - The listing below writes out the constant *names* for readability, so you can see which message goes with which code. Substitute each constant's value when you implement it: `UNKNOWN` becomes `0`, `MISSING_REQUEST` becomes `100`, and so on.
  - **If your language can't use numeric keys in an object literal**, or can't reference a constant as a key in one, don't fight it. Build the map lazily instead: the first time `getDefaultMessage()` is called, populate an object or dictionary with explicit assignments, then reuse it. As a bonus, a program that never hits an error never does the work at all.
- **Value**: Use the following shape:
```
    {
        UNKNOWN: "An unknown error has occurred.",

        MISSING_REQUEST: "Missing/empty request.",

        INVALID_REQUEST: "Invalid request.",

        MISSING_PARAMETER: "Missing required parameter.",

        INVALID_PARAMETER: "Invalid parameter.",
        
        EXPIRED_SESSION: "Your session has expired.",
        
        MAX_COMPONENTS_EXCEEDED: "Maximum number of components, for a single request, has been exceeded. (Maximum is 10)",
        
        MEMORY_EXCEEDED: "Your request has exceeded the maximum allowed memory use on the server.",
        
        TIMED_OUT: "Your request took too long to complete and timed out.",
        
        LOGIN_REQUIRED: "You must be logged in to do that.",
        
        CANCELLED_SESSION: "Your session was cancelled on the server.",
        
        INVALID_APP_ID: "Invalid App ID.",
        
        INVALID_ENCRYPTION: "An encrypted object failed to decrypt on the server. Make sure you are using the correct key, cipher, and encoding format.",
        
        INVALID_MEDAL_ID: "Requested Medal does not exist, or is not associated with this App ID.",
        
        INVALID_SCOREBOARD_ID: "Requested ScoreBoard does not exist, or is not associated with this App ID.",
        
        INVALID_SAVESLOT_ID: "Requested SaveSlot does not exist, or is not associated with this App ID.",
        
        BAD_REQUEST: "There was a problem sending your request.",
        
        USER_FORBIDDEN: "Forbidden.",
        
        NOT_FOUND: "Page not found.",
        
        TOO_MANY_REQUESTS: "You are making too many requests.",
        
        SERVER_ERROR: "An unexpected error has occurred on the server. If error persists, contact support.",
        
        SERVER_UNAVAILABLE: "The server is currently down, try again later.",
        
        GATEWAY_TIMEOUT: "Unable to reach the server, try again later.",

        INVALID_RESPONSE: "Invalid response received from server."
    }
```

---

## Public Static API
These are methods that can be used globally, by any script, without creating an object first.

### getDefaultMessage(errorCode) 

#### Purpose:
Gets the default error message associated with the provided error code (or falls back to the `UNKNOWN` error message).

#### Parameters: 
`errorCode`
- **Description**: An error code. Should match one of the defined constants.
- **Type**: Number
- **Optional**
- **Default Value**: 0 (UNKNOWN)

#### Returns:
`message`:
- **Description**: The error message string for the provided code, or the UNKNOWN error message if code is not found
- **Type**: String
- **Required**

#### Notes:
- Always returns a string, never null or undefined
- Falls back to UNKNOWN message if errorCode doesn't match any known codes

#### Behavior:
- Check if `errorCode` exists as a key in the `errorMessages` object or dictionary
  - If it exists:
    - Return the error message associated with `errorCode`
  - Otherwise:
    - Return the error message associated with key `0` (UNKNOWN)

---

### getError(errorCode, errorMessage, appendMessage)

#### Purpose: 
Generates an Error model instance with the specified code and message. Whenever you can, provide a more specific `errorMessage`, or append one to the default message.

#### Parameters: 
`errorCode`
- **Description**: An error code. Should match one of the defined constants.
- **Type**: Number
- **Optional**
- **Default Value**: 0 (UNKNOWN)

`errorMessage`
- **Description**: A message providing more details about the error.
- **Type**: String or null
- **Optional**
- **Default Value**: null

`appendMessage`
- **Description**: Set this to true to append `errorMessage` to the end of the default message associated with the `errorCode`. If no `errorMessage` is provided, this will be ignored.
- **Type**: Boolean
- **Optional**
- **Default Value**: false
- **Order**: the **default message comes first**, then the custom one. For example: `"Your session has expired. Attempt was made at 3:45 PM"`.

#### Returns:
`errorModel`:
- **Description**: A new Error model instance with code and message properties set
- **Type**: `NewgroundsIO.models.objects.Error`
- **Required**

#### Notes:
- The returned Error model has `objectType` set to "object" and `objectName` set to "Error"
- When `appendMessage` is true, the **default** message for the code comes first, followed by the custom `errorMessage`
- Invalid error codes will fall back to UNKNOWN message via `getDefaultMessage()`

#### Behavior:

- Create the Error model **through the object factory**, requesting it by its schema name, `"Error"`. Don't name the class directly. Most languages already have an `Error` type of their own, so the generated class usually gets renamed (to something like `NgioError`), and the factory is what owns that mapping.
- Set the `code` property of `errorModel` to `errorCode`

- If `errorMessage` is null, undefined, **or an empty string**:
  - Set `errorMessage` to the value of `getDefaultMessage(errorCode)`
  - Set `appendMessage` to false, since we have nothing to append

- If `appendMessage` is true:
  - Set `errorMessage` to `getDefaultMessage(errorCode)`, then a space, then `errorMessage`. Default first.

- Set the `message` property of `errorModel` to `errorMessage`

- Return `errorModel`

