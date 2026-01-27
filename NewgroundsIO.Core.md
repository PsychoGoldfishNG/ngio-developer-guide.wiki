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
- Create new `NewgroundsIO.models.objects.Execute` called `executeModel`
- Set `executeModel.core` to this Core instance
- Call `executeModel.setComponent(componentModel)` to wrap the component for the server
- Call `sendRequest(executeModel, componentModel.redirect, callback)`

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
- If `toExecute` is an array/list:
  - Call `requestModel.setExecuteList(toExecute)` to attach the components
- Otherwise:
  - Call `requestModel.setExecute(toExecute)` to attach the component
- Convert to JSON string:
  - Call `requestModel.prepareForJson()` to get a plain object (handles encryption automatically)
  - Use your JSON encoder to convert the object to `requestString`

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
