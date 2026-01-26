# Model Generation Guide

## Overview

This guide explains how to generate object, component, and result models for your Newgrounds.io library implementation. Models can be generated automatically from the official JSON schema or manually from the API documentation.

This document describes:
- Structure of the official JSON schema
- How to parse and generate models from the schema
- Special handling required for specific models
- Recommended helper methods for common operations
- Extension patterns for BaseObject, BaseComponent, and BaseResult classes

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Extending Base Classes

Before diving into model generation, understand that all generated models must extend one of three base classes. Each base class provides core functionality and requires specific properties to be set.

For detailed documentation of each base class, see:
- **[BaseObject](NewgroundsIO.models.BaseObject.md)**
- **[BaseComponent](NewgroundsIO.models.BaseComponent.md)**
- **[BaseResult](NewgroundsIO.models.BaseResult.md)**

### Extending BaseObject

Object models (User, Medal, Session, etc.) should extend **[BaseObject](NewgroundsIO.models.BaseObject.md)** and:
- Set `objectType` to "object"
- Set `objectName` to the model name (e.g., "User", "Medal")
- Define `propertyNames` array/list with all property names
- Define `requiredProperties` array/list with required property names
- Define `castTypes` object/dictionary mapping properties to their types
- Implement additional helper methods as needed (see Recommended Helper Methods section)

### Extending BaseComponent

Component models should extend **[BaseComponent](NewgroundsIO.models.BaseComponent.md)** and:
- Set `objectType` to "component"
- Set `objectName` to the full component path (e.g., "Medal.unlock")
- Set `isSecure` appropriately (typically true for components that modify user data)
- Set `requiresSession` appropriately (typically true for components that need user authentication)
- Set `isRedirect` appropriately (typically true for components that launch in a new browser, such as all "Loader" components)
- Define all component-specific parameters as properties

### Extending BaseResult

Result models should extend **[BaseResult](NewgroundsIO.models.BaseResult.md)** and:
- Set `objectType` to "result"
- Set `objectName` to match the corresponding component (e.g., "Medal.unlock")
- Define all result-specific properties
- Inherit `success` and `error` properties from [BaseResult](NewgroundsIO.models.BaseResult.md)

---

## Official JSON Schema

On the [Newgrounds.IO](https://www.newgrounds.io) site, we host a JSON Schema that outlines the structure of object models, and component models (including the structure of their corresponding result objects).

You can find this document at [https://www.newgrounds.io/help/objects_and_components.json](https://www.newgrounds.io/help/objects_and_components.json).

The structure of this document will be outlined below.

## Model Generation Tool

We have a NodeJS application you can install into your library project at [https://github.com/PsychoGoldfishNG/ngio-object-model-generator](https://github.com/PsychoGoldfishNG/ngio-object-model-generator).

**Note**: This tool is currently under active development and should be used as a reference rather than a final implementation guide.

### What It Does

The tool automates the creation of your entire Newgrounds.io library by:

1. **Generating Skeleton Files** - Creates generic template files (not tied to any specific programming language) for all core classes ([Core](NewgroundsIO.Core.md), [AppState](NewgroundsIO.AppState.md), [Errors](NewgroundsIO.Errors.md), [SessionStatus](NewgroundsIO.SessionStatus.md), and the three base classes) structured similarly to the .md documentation files in this guide.

2. **Creating Template Skeletons** - Generates skeleton template files for model generation that you can customize for your target language.

3. **Building Model Classes** - Uses your customized templates to automatically generate all object, component, and result model classes from the official JSON schema.

### Typical Workflow

The general process for using the tool:

1. Install the model generator into your project
2. Generate a configuration file with language-specific rules and preferences
3. Run the skeleton generation command to create all core class skeletons and template skeletons
4. Translate the skeleton files from the generic template format to your target programming language
5. Customize the template skeletons for your language's syntax and conventions
6. Run the model generation command to build all model classes using your templates
7. Re-run model generation whenever new features are added to the API

This approach means you only need to write the core classes once, and the tool handles generating and updating all the model classes as the API evolves.

**For detailed installation and usage instructions**, consult the tool's documentation at the GitHub repository.

---

### Alternative Approaches

If you prefer not to use the automated tool, you have two options:

**1. Work directly with the JSON Schema** - Parse and process the official JSON schema file yourself. This gives you complete control but requires understanding the schema structure. See the next section for details.

**2. Use the Official Documentation** - Build models manually using the human-readable API documentation:
- **[Object Models](https://www.newgrounds.io/help/objects)** - Details on structuring object models with property definitions and types
- **[Components List](https://www.newgrounds.io/help/components/)** - Complete component documentation with parameters and result properties

Both sources contain the same information, just in different formats. Choose whichever approach works best for your workflow.

**Note**: Regardless of which approach you use, you should still follow the design patterns and special handling outlined in this guide.

## Understanding Model Structure

Whether you're parsing the JSON schema, reading the web documentation, or using the generator tool, it's helpful to understand how models are organized and structured.

### JSON Schema Structure

If you're working with the JSON schema file directly, you'll need to understand its structure. Once parsed, the schema is a single object/dictionary with 2 main properties:

`objects`
- **Type**: Object/Dictionary
- **Description**: Contains all general object models (things like User, Medal, Session, etc.)

`components`
- **Type**: Object/Dictionary
- **Description**: Contains all component models and their corresponding result models

### Object Model References

Throughout the JSON schema, any `description` or `notes` values may reference other object models. These references are prefixed with a # (hash) symbol (e.g., "Returns a #User object").

When processing these strings, you can use string replacement functions to format the references to match your library's namespace conventions. For example:
- `#User` → `NewgroundsIO.models.objects.User`
- `#Error` → `NewgroundsIO.models.objects.Error`
- `#Medal` → `NewgroundsIO.models.objects.Medal`

This allows the schema to remain language-agnostic while providing clear references to model types.

Let's dig a little deeper.

### objects

The `objects` section defines all general-purpose object models like users, medals, sessions, etc. Object names use UpperCamelCase (first letter is always capitalized).

Examples include: `User`, `Error`, `Medal`, `ScoreBoard`, `Session`, `SaveSlot`, etc.

Each of these objects can have the following keys:

`description`
- **Type**: String
- **Description**: A text description of the object itself.

`notes`
- **Type**: String
- **Optional**
- **Description**: Additional notes on how this object may be used. This property may be missing from objects that have no extra notes.

`properties`
- **Type**: Object/Dictionary
- **Description**: Contains the properties this object model should have, with each property name as a key and its definition as the value. See **Property Objects** below for the structure of property definitions.

**Note**: Both `description` and `notes` can be used when generating comments and documentation. These strings may contain references to object models. See the **Object Model References** section above for details on handling them.

#### Property Objects

Each property definition includes metadata to help you generate proper code, comments, and validation. The following fields may be present:

`description`
- **Type**: String
- **Description**: A text description of what the property is for. May contain object model references (see **Object Model References** section).

`required`
- **Type**: Boolean
- **Optional**
- **Description**: When true, this property must be set for the model instance to be considered valid. When false or absent, the property is optional.

`not_required_if`
- **Type**: String
- **Optional**
- **Description**: Contains the name of another property. When that other property has a value, this property becomes optional (even if `required` is true). Currently used by the Execute model for conditional requirements.

`not_used_if`
- **Type**: String
- **Optional**
- **Description**: Contains the name of another property. When that other property has a value, this property should be excluded from JSON encoding. Currently used by the Execute model for mutually exclusive properties.

`type`
- **Type**: String
- **Optional**
- **Description**: Specifies the data type for this property's value. Possible values: 'string', 'int', 'float', 'boolean', 'object', or 'mixed'. Use this to validate and cast property values in your implementation.

`object`
- **Type**: String
- **Optional**
- **Description**: When present, indicates this property should be an instance of a specific object model (e.g., "User", "Medal", "ScoreBoard"). Use this to create properly typed object instances.

`array`
- **Type**: Object/Dictionary
- **Optional**
- **Description**: When present, indicates this property contains an array/list of values. The array definition includes nested fields that specify what type the array elements should be:

  - `type`
    - **Type**: String
    - **Optional**
    - **Description**: Specifies the data type for array elements. Possible values: 'string', 'int', 'float', 'boolean', 'object', or 'mixed'.

  - `object`
    - **Type**: String
    - **Optional**
    - **Description**: When present, indicates array elements should be instances of a specific object model (e.g., "User", "Medal", "ScoreBoard").

##### Mixed Type Handling

Some properties may have both an **array** definition AND a **type** or **object** definition. This means the property can accept either a single value OR an array/list of values.

In your model classes, you may want to store each case separately with different getter methods, and include a `propertyIsArray()` method to check which type is being used. Strongly-typed languages will especially benefit from this approach.

For example, the **NewgroundsIO.models.objects.Request** model can set the `execute` property to either a single **Execute** model, or an array/list containing multiple **Execute** models. Your class could have 3 methods to help with this: `executeIsArray()`, `getExecute()`, and `getExecuteArray()`. You may also need to override the `prepareForJson()` method to include the appropriate value for encoding.

---

### components

The `components` section defines all API components (actions you can execute on the server). Components are organized by scope (like "Medal", "ScoreBoard", "CloudSave"), with each scope containing one or more component methods.

For example, the "Medal" scope includes component methods like "getList", "unlock", etc.

Each component object has the same structure as objects described above:

`description`
- **Type**: String
- **Description**: A text description of what the component does.

`parameters`
- **Type**: Object/Dictionary
- **Description**: Contains the parameters this component accepts, with each parameter name as a key. Uses the same Property Object structure described above.

`result`
- **Type**: Object/Dictionary
- **Description**: Defines the properties returned in a successful result. Has a `properties` key that uses the same Property Object structure.

`notes`
- **Type**: String
- **Optional**
- **Description**: Additional notes on how this component may be used.

**Generating Component Models**:
- Component models should be named using the full path (e.g., `NewgroundsIO.models.components.Medal.unlock` for the Medal.unlock component)
- Set `objectName` to the component's full path (e.g., "Medal.unlock" for the Medal.unlock component)
- Parameters become properties of the component model
- Use the schema to determine which parameters are required

**Generating Result Models**:
- Result models mirror component structure (e.g., `NewgroundsIO.models.results.Medal.unlock` for the Medal.unlock component)
- Set `objectName` to match the corresponding component (e.g., "Medal.unlock" for the Medal.unlock result)
- Properties from the `result.properties` become properties of the result model
- All result models extend [BaseResult](NewgroundsIO.models.BaseResult.md) which provides `success` and `error` properties

---

## Object Factory Pattern

When processing server responses, you'll need to create instances of the correct model classes for result objects. An Object Factory is a centralized helper that maps object/component names to their corresponding model classes, making it easy to create the right type of model from JSON data (plain objects/dictionaries).

### Purpose

The factory should:
- Map `objectType.objectName` strings to model classes (e.g., "object.User" → User class, "result.Medal.unlock" → Medal.unlock result class)
- Create an instance of the appropriate model class when given a plain object/dictionary from JSON
- Handle both object models and result models

### Implementation Pattern

**createInstance(objectType, objectName, data)**

**Purpose**: Creates a model instance from plain object/dictionary data.

**Parameters**:
`objectType`
- **Description**: The type of object ("object", "component", or "result")
- **Type**: String
- **Required**

`objectName`
- **Description**: The name of the object/component (e.g., "User", "Medal.unlock")
- **Type**: String
- **Required**

`data`
- **Description**: Plain object/dictionary data to populate the instance with
- **Type**: Object/Dictionary
- **Optional**

**Returns**: Model instance of the appropriate class

**Behavior**:
- Build lookup key from objectType and objectName (e.g., "object.User", "result.Medal.unlock")
- Look up corresponding model class in your class mapping/dictionary
- Create new instance of that class
- If data provided: Call `importFromObject(data)` on the instance
- Return the instance

**Usage Examples**:
- Response model might use factory to create result models from JSON data
- Execute model might use factory to validate component types
- [AppState](NewgroundsIO.AppState.md) might use factory when loading saved state from storage

---

## Special Objects

These **object** models require special handling beyond the standard [BaseObject](NewgroundsIO.models.BaseObject.md) implementation:

### Execute Model

The Execute object is used to format any component data being sent to the server. This object is responsible for wrapping component instances into the format expected by the Newgrounds.io API server.

#### Special Properties
`component`
- **Description**: The name of the component being executed (e.g., "Medal.unlock")
- **Type**: String
- **Derived From**: Set automatically by `setComponent()` using component's `getObjectName()`

`parameters`
- **Description**: The parameters to execute the component with
- **Type**: Object/Dictionary
- **Derived From**: Set automatically by `setComponent()` using component's `prepareForJson()`

`secure`
- **Description**: Encrypted/encoded string containing the component and parameters (used when component.isSecure is true)
- **Type**: String
- **Derived From**: Created by encrypting the formatted component object using `core.encryptData()`

#### Special Methods

##### setComponent(componentModel)

**Purpose**: Attaches a component model instance and formats it for server transmission.

**Parameters**:
`componentModel`
- **Description**: A component model instance with all required properties set
- **Type**: Any [BaseComponent](NewgroundsIO.models.BaseComponent.md) model
- **Required**

**Returns**: Nothing.

**Behavior**:
- Store reference to `componentModel`
- Call `componentModel.getObjectName()` and store as `component` property
- If `componentModel.isSecure` is false:
  - Call `componentModel.prepareForJson()` and store as `parameters` property
- If `componentModel.isSecure` is true:
  - Create temporary object/dictionary with `component` and `parameters` properties
  - Convert temporary object/dictionary to JSON string
  - Call **[core](NewgroundsIO.Core.md)**.`encryptData(jsonString)` and store result as `secure` property

##### prepareForJson() Override

**Purpose**: Returns properly formatted object/dictionary for JSON encoding.

**Returns**: Object/dictionary formatted for API gateway

**Behavior**:
- If component is secure (has `secure` property):
  - Return object/dictionary with single `secure` property: `{ secure: <encrypted string> }`
- If component is not secure:
  - Return object/dictionary with `component` and `parameters` properties: `{ component: <name>, parameters: <object> }`

**Note**: For array/list support (multiple components in one request), this method would return an array/list of formatted objects instead.

---

### Result Model

While the JSON schema includes a generic Result model definition, it's not intended to be instantiated directly. Instead, use the specific result model that corresponds to each component (e.g., `Medal.unlock` returns `NewgroundsIO.models.results.Medal.unlock`).

All result models extend [BaseResult](NewgroundsIO.models.BaseResult.md) and inherit the `success` and `error` properties.

Do not generate this model. **BaseResult** already serves its purpose.

---

### Response Model

The Response object contains results from executed components.

#### Special Handling

`result`
- **Description**: The result(s) from executed component(s)
- **Type**: Mixed - Single [BaseResult](NewgroundsIO.models.BaseResult.md) instance or array/list of [BaseResult](NewgroundsIO.models.BaseResult.md) instances
- **Notes**: When populating this property via `importFromObject()`, you should instantiate the specific result model that corresponds to the component that was executed

**Implementation Notes**:
- Use an Object Factory pattern to map component names to result model classes
- Check if response contains single result or array/list of results
- For each result, determine component name and instantiate appropriate result model
- Automatically call **[appState](NewgroundsIO.AppState.md)**`.setValueFromResult()` for each result to update local state

---

## Recommended Helper Methods for Object Models

Some object models benefit from additional convenience methods beyond the base properties. Consider adding the following:

### Session Model

#### Custom Property: verified

**Important**: The `verified` property is NOT part of any component result from the server. You must add this as a custom property to your Session model implementation.

**Type**: Boolean  
**Purpose**: Tracks whether the session has been validated with the server.  
**Default Value**: false

**When to set**:
- Set to **false** initially when creating a new session
- Set to **false** when loading a session ID from local storage or URL parameters
- Set to **true** after `App.checkSession` or `App.startSession` completes successfully
- Reset to **false** when `clearSessionData()` is called

This property allows your code to distinguish between a session that exists locally but hasn't been verified versus one that has been confirmed by the server.

#### clearSessionData()

**Purpose**: Clears session-specific data to return the session to an unauthenticated state (as if no user is logged in).

**Returns**: Nothing

**Behavior**:
- Set `id` to null
- Set `user` to null
- Set `passport_url` to null
- Set `expired` to false
- Set `remember` to false
- Set `verified` to false

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState.md)**`.getSessionStatus()` when a session expires or is cancelled, and by **[AppState](NewgroundsIO.AppState.md)**`.clearSession()` when logging out. It does NOT delete the session - it just clears the user authentication data while keeping the session structure intact.

---

### Medal Model

#### unlock(callback)

**Purpose**: Convenience wrapper for executing the Medal.unlock component using this medal's ID.

**Parameters**:
`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The Medal.unlock result object (or null if already unlocked or error occurred)
- **Type**: `NewgroundsIO.models.results.Medal.unlock` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Check if this medal's `unlocked` property is already true
  - If yes: Call callback immediately (if provided) with (null, null) and return
- Create new `NewgroundsIO.models.components.Medal.unlock` instance
- Set component's `id` property to this medal's `id`
- Call **[core](NewgroundsIO.Core.md)**`.executeComponent(component, callback)`

---

#### clearSessionData()

**Purpose**: Clears session-specific data to return the medal to its unauthenticated state.

**Returns**: Nothing

**Behavior**:
- Set `unlocked` to false

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState.md)**`.onSessionCleared()` when the user's session expires or is cleared. It resets the medal to reflect only server-defined state, not user-specific unlock status.

---

### SaveSlot Model

#### hasData()

**Purpose**: Checks if this save slot contains any saved data.

**Returns**: Boolean - false if `url` property is empty or null, true otherwise

**Behavior**:
- Return false if `url` is null, undefined, or empty string
- Return true otherwise

---

#### clear(callback)

**Purpose**: Clears all data from this save slot.

**Parameters**:
`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The CloudSave.clear result object
- **Type**: `NewgroundsIO.models.results.CloudSave.clear` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create new `NewgroundsIO.models.components.CloudSave.clear` instance
- Set component's `id` property to this slot's `id`
- Call **[core](NewgroundsIO.Core.md)**`.executeComponent(component, callback)`

---

#### loadRaw(callback)

**Purpose**: Downloads raw data from this save slot's URL.

**Parameters**:
`callback`
- **Signature**: `callback(rawData, error)`
- **Type**: Function
- **Required**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`rawData`
- **Description**: The raw string data from the save slot
- **Type**: String or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Check if `hasData()` is false
  - If yes: Create error object indicating no data available
  - Call callback with (null, errorObject) and return
- Make HTTP GET request to the `url` property
- On success: Call callback with (responseText, null)
- On failure: Call callback with (null, errorObject)

---

#### load(callback)

**Purpose**: Downloads and decodes data from this save slot.

**Parameters**:
`callback`
- **Signature**: `callback(decodedData, error)`
- **Type**: Function
- **Required**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`decodedData`
- **Description**: The decoded data object/dictionary from the save slot
- **Type**: Object/Dictionary or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Call `loadRaw()` with internal callback
- On success:
  - Try to decode raw data (JSON.parse or platform equivalent)
  - Call callback with (decodedData, null)
- On failure:
  - Call callback with (null, error)

---

#### setDataRaw(data, callback)

**Purpose**: Saves raw string data to this save slot.

**Parameters**:
`data`
- **Description**: The raw data string to save
- **Type**: String
- **Required**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The CloudSave.setData result object
- **Type**: `NewgroundsIO.models.results.CloudSave.setData` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create new `NewgroundsIO.models.components.CloudSave.setData` instance
- Set component's `id` property to this slot's `id`
- Set component's `data` property to provided data string
- Call **[core](NewgroundsIO.Core.md)**`.executeComponent(component, callback)`

---

#### setData(dataObject, callback)

**Purpose**: Encodes and saves structured data to this save slot.

**Parameters**:
`dataObject`
- **Description**: The data to encode and save
- **Type**: Object/Dictionary/Structure
- **Required**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The CloudSave.setData result object
- **Type**: `NewgroundsIO.models.results.CloudSave.setData` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Convert dataObject to JSON string (or platform equivalent)
- Call `setDataRaw(jsonString, callback)`

---

#### clearSessionData()

**Purpose**: Clears session-specific data to return the save slot to its unauthenticated state.

**Returns**: Nothing

**Behavior**:
- Set `datetime` to null
- Set `timestamp` to 0
- Set `size` to 0
- Set `url` to null

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState.md)**`.onSessionCleared()` when the user's session expires or is cleared. It clears user-specific save slot data while keeping the slot structure intact.

---

### ScoreBoard Model

#### getScores(filters, callback)

**Purpose**: Retrieves scores from this scoreboard with optional filtering.

**Parameters**:
`filters`
- **Description**: Object/dictionary containing filter parameters (period, social, skip, limit, user, tag)
- **Type**: Object/Dictionary
- **Optional**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The ScoreBoard.getScores result object
- **Type**: `NewgroundsIO.models.results.ScoreBoard.getScores` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create new `NewgroundsIO.models.components.ScoreBoard.getScores` instance
- Set component's `id` property to this scoreboard's `id`
- If filters provided:
  - Validate filter values against allowed options
  - Apply each valid filter to the component
- Call **[core](NewgroundsIO.Core.md)**`.executeComponent(component, callback)`

---

#### postScore(value, tag, callback)

**Purpose**: Posts a new score to this scoreboard.

**Parameters**:
`value`
- **Description**: The numeric score value to post
- **Type**: Number
- **Required**

`tag`
- **Description**: Optional tag for categorizing the score
- **Type**: String
- **Optional**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The ScoreBoard.postScore result object
- **Type**: `NewgroundsIO.models.results.ScoreBoard.postScore` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create new `NewgroundsIO.models.components.ScoreBoard.postScore` instance
- Set component's `id` property to this scoreboard's `id`
- Set component's `value` property to provided value
- If tag provided: Set component's `tag` property to provided tag
- Call **[core](NewgroundsIO.Core.md)**`.executeComponent(component, callback)`
