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

Before we get into model generation, know that every generated model extends one of three base classes. Each base class provides shared functionality and expects certain properties to be set.

For detailed documentation of each base class, see:
- **[BaseObject](NewgroundsIO.BaseObject)**
- **[BaseComponent](NewgroundsIO.BaseComponent)**
- **[BaseResult](NewgroundsIO.BaseResult)**

### Extending BaseObject

Object models (User, Medal, Session, etc.) should extend **[BaseObject](NewgroundsIO.BaseObject)** and:
- Set `objectType` to "object"
- Set `objectName` to the model name (e.g., "User", "Medal")
- Define `propertyNames` array or list with all property names
- Define `requiredProperties` array or list with required property names
- Define `castTypes` object or dictionary mapping properties to their types
- Implement additional helper methods as needed (see Recommended Helper Methods section)

### Extending BaseComponent

Component models should extend **[BaseComponent](NewgroundsIO.BaseComponent)** and:
- Set `objectType` to "component"
- Set `objectName` to the full component path (e.g., "Medal.unlock")
- Set `isSecure` appropriately (typically true for components that modify user data)
- Set `requiresSession` appropriately (true when a session ID has to be sent, which is **not** the same thing as needing a signed-in user)
- Set `requiresLogin` appropriately (true when a validated login is required; absent from the schema means false)
- Set `redirect` appropriately (typically true for components that launch in a new browser, such as all "Loader" components)
- Define all component-specific parameters as properties

### Extending BaseResult

Result models should extend **[BaseResult](NewgroundsIO.BaseResult)** and:
- Set `objectType` to "result"
- Set `objectName` to match the corresponding component (e.g., "Medal.unlock")
- Define all result-specific properties
- Inherit `success` and `error` properties from [BaseResult](NewgroundsIO.BaseResult)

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

1. **Generating Skeleton Files** - Creates generic template files, not tied to any specific programming language, for all core classes: [Core](NewgroundsIO.Core), [AppState](NewgroundsIO.AppState), [Errors](NewgroundsIO.Errors), [SessionStatus](NewgroundsIO.SessionStatus), and the three base classes. They're structured similarly to the .md documentation files in this guide. The [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) and [HttpResponseHelper](NewgroundsIO.HttpResponseHelper) serialization helpers come at the end of the `Core` skeleton, so split them into their own files if that's more idiomatic for your language.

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

If you're working with the JSON schema file directly, you'll need to understand its structure. Once parsed, the schema is a single object or dictionary with 2 main properties:

`objects`
- **Type**: Object or Dictionary
- **Description**: Contains all general object models (things like User, Medal, Session, etc.)

`components`
- **Type**: Object or Dictionary
- **Description**: Contains all component models and their corresponding result models

### Object Model References

Throughout the JSON schema, any `description` or `notes` values may reference other object models. These references are prefixed with a # (hash) symbol (e.g., "Returns a #User object").

When processing these strings, you can use string replacement functions to format the references to match your library's namespace conventions. For example:
- `#User` becomes `NewgroundsIO.models.objects.User`
- `#Error` becomes `NewgroundsIO.models.objects.Error`
- `#Medal` becomes `NewgroundsIO.models.objects.Medal`

This allows the schema to remain language-agnostic while providing clear references to model types.

Let's dig a little deeper.

### objects

The `objects` section defines all general-purpose object models like users, medals, sessions, etc. Object names use PascalCase (first letter is always capitalized).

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
- **Type**: Object or Dictionary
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

**No current generator works out conditional requiredness from either attribute on its own.**
A model built from a schema that uses `not_required_if` or `not_used_if` still gets its
`requiredProperties` generated as though the attribute weren't there. For `Execute`'s
`component` and `secure` pair, that comes out wrong either way, since each one looks required
on its own but neither actually is. The fix is a hand-written `getPreflightError()` override
on the model, added by whoever writes that model, enforcing the real rule directly. For
`Execute` that means `MISSING_PARAMETER` if neither `component` nor `secure` is set, and
`INVALID_PARAMETER` if both are. Use that as your worked example any time a schema property
uses either attribute.

`extract_from`
- **Type**: String
- **Optional**
- **Description**: For wrapper ergonomics, indicates this parameter can be extracted from a parent model object. Example: several components accept an `id` that can be pulled from a `Medal` or `ScoreBoard` model.

`type`
- **Type**: String
- **Optional**
- **Description**: Specifies the data type for this property's value. Possible values: 'string', 'int', 'float', 'boolean', 'object', or 'mixed'. Use this to validate and cast property values in your implementation.

`object`
- **Type**: String
- **Optional**
- **Description**: When present, indicates this property should be an instance of a specific object model (e.g., "User", "Medal", "ScoreBoard"). Use this to create properly typed object instances.

`array`
- **Type**: Object or Dictionary
- **Optional**
- **Description**: When present, indicates this property contains an array or list of values. The `array` definition includes nested fields that specify what type its elements should be:

  - `type`
    - **Type**: String
    - **Optional**
    - **Description**: Specifies the data type for array elements. Possible values: 'string', 'int', 'float', 'boolean', 'object', or 'mixed'.

  - `object`
    - **Type**: String
    - **Optional**
    - **Description**: When present, indicates array elements should be instances of a specific object model (e.g., "User", "Medal", "ScoreBoard").

##### Mixed Type Handling

Some properties may have both an **array** definition AND a **type** or **object** definition. This means the property can accept either a single value OR an array or list of values.

**Implementation Pattern:**

When a property can hold either a single value or an array or list of them, implement special setter methods that maintain BOTH versions internally:

1. **Create Two Internal Properties:**
   - `propertyName` - Stores the single value
   - `propertyNameList` - Stores the array or list of values

2. **Implement Specialized Setters:**
   
   `setPropertyName(value)`
   - **Purpose**: Sets a single value and clears the array or list
   - **Behavior**:
     - Set `propertyName` to the provided value
     - Set `propertyNameList` to null/empty
   
   `setPropertyNameList(values)`
   - **Purpose**: Sets an array or list of values and clears the single value
   - **Behavior**:
     - Set `propertyNameList` to the provided array or list
     - Set `propertyName` to null

3. **Implement Helper Methods:**
   
   `propertyNameIsList()`
   - **Returns**: Boolean - true if using list format, false if using single value
   - **Behavior**: Check if `propertyNameList` is not null/empty
   
   `getPropertyName()`
   - **Returns**: The single value or null
   
   `getPropertyNameList()`
   - **Returns**: The array or list, or null

   > `propertyNameIsList` here is a placeholder standing in for the real property:
   > `Request.execute` uses `executeIsList()` and `Response.result` uses `resultIsList()`.

4. **Override `toObject()`**, in the cases where the model owns its own output format:
   - Check which version is set using the is-list helper
   - Include only the appropriate property in the returned object or dictionary
   - Example:
     ```
     FUNCTION toObject(recursive, excludeNulls): object
         CREATE obj AS parent.toObject(recursive, excludeNulls)

         IF resultIsList() THEN
             SET obj['result'] TO resultList
         ELSE IF result is not null THEN
             SET obj['result'] TO result
         END IF

         RETURN obj
     END FUNCTION
     ```

   Override `toObject()`, not `prepareForJson()`. `prepareForJson()` is defined as
   `toObject(true, true)`, so overriding the outer one leaves the inner one wrong and
   anything calling `toObject()` directly still gets the unfixed shape.

**Example Implementation:**

For the **NewgroundsIO.models.objects.Request** model's `execute` property (which accepts either a single **Execute** model or an array or list of **Execute** models):

- Properties: `execute` and `executeList`
- Setters: `setExecute(value)` and `setExecuteList(values)`
- Helpers: `executeIsList()`, `getExecute()`, `getExecuteList()`

`Request` is the exception to step 4, since it needs **no** serialization override at all. Its payload gets assembled by [HttpRequestHelper](NewgroundsIO.HttpRequestHelper), which reads these accessors directly. See [Where serialization lives](#where-serialization-lives). Implement the properties, setters, and helpers, and stop there.

This pattern keeps you type-safe in strongly-typed languages while still handling the API's mixed-type properties.

---

### components

The `components` section defines all API components (actions you can execute on the server). Components are organized by scope (like "Medal", "ScoreBoard", "CloudSave"), with each scope containing one or more component methods.

For example, the "Medal" scope includes component methods like "getList", "unlock", etc.

Each component scope has this structure:

`class`
- **Type**: String
- **Description**: The scope/class name used for generated namespaces.

`description`
- **Type**: String
- **Description**: A text description of the component scope.

`methods`
- **Type**: Object or Dictionary
- **Description**: Map of component methods in this scope.

Each method object inside `methods` contains:

`description`
- **Type**: String
- **Description**: A text description of what the component method does.

`params`
- **Type**: Object or Dictionary
- **Description**: Parameters this component accepts, keyed by parameter name. Uses the same Property Object structure described above.

`return`
- **Type**: Object or Dictionary
- **Optional**
- **Description**: Properties returned in a successful result, keyed directly by property name.

`secure`
- **Type**: Boolean
- **Optional**
- **Description**: Indicates the component should be encrypted before transport.

`require_session`
- **Type**: Boolean
- **Optional**
- **Description**: Indicates a session ID has to be included in the request envelope. That's all it means.

`require_login`
- **Type**: Boolean
- **Optional**
- **Description**: Indicates a **validated login** is required, not just a session ID. A guest session satisfies `require_session` and still gets refused with 110 by these. It's *not* a parameter, since nothing asks the caller to pass a user object, which is why the flag isn't called `require_user`. Treat an absent flag as false, and never infer it from `require_session`. See [BaseComponent](NewgroundsIO.BaseComponent#getpreflighterror).

`redirect`
- **Type**: Boolean
- **Optional**
- **Description**: Indicates the component performs browser redirect behavior.

**Generating Component Models**:
- Component models should be named using the full path (e.g., `NewgroundsIO.models.components.Medal.unlock` for the Medal.unlock component)
- Set `objectName` to the component's full path (e.g., "Medal.unlock" for the Medal.unlock component)
- Parameters from `params` become properties of the component model
- Use the schema to determine which parameters are required

**Generating Result Models**:
- Result models mirror component structure (e.g., `NewgroundsIO.models.results.Medal.unlockResult` for the Medal.unlock component)
- Set `objectName` to match the corresponding component (e.g., "Medal.unlock" for the Medal.unlock result)
- Properties from `return` become properties of the result model
- All result models extend [BaseResult](NewgroundsIO.BaseResult) which provides `success` and `error` properties

---

## Object Factory Pattern

When processing server responses, you'll need to create instances of the correct model classes for result objects. An Object Factory is a centralized helper that maps object/component names to their corresponding model classes, making it easy to create the right type of model from JSON data (plain objects/dictionaries).

The factory is **not optional**, and it isn't only for response parsing. It's the single place that turns a type *name* into an instance, and several parts of the library only ever have a name to work with. `castToExpectedType` receives `"Medal"` as a runtime string, and `Core.callComponent` receives `"Medal.unlock"` the same way. Without a factory, those have nothing to resolve with.

Since the factory gets generated from the same schema as the models, it always covers exactly the types you built.

### Three methods, not one

Provide **three** entry points rather than one generic one. Components and results are addressed by scope *and* method, so collapsing them into a single dotted string means every caller has to assemble a name that the factory then has to take apart again.

| Method | Parameters | Example call |
|---|---|---|
| `CreateObject` | `name, data, core` | `CreateObject("Medal", medalData, core)` |
| `CreateComponent` | `component, method, data, core` | `CreateComponent("Medal", "unlock", null, core)` |
| `CreateResult` | `component, method, data, core` | `CreateResult("Medal", "unlock", resultData, core)` |

Each one returns the model instance, or **null** if the name doesn't resolve. Callers have to handle null, since the object-model path in particular passes dotted names that deliberately have no match.

### The construction order matters

All three follow the same three steps, in this order:

1. **Construct with no arguments.**
2. **Assign `core`.**
3. **Import the data**, if any was given.

Don't accept the data in the constructor. `importFromObject` casts nested values by calling back into the factory, and that nested call needs `core` to already be set. Otherwise the level below can't build *its* nested objects, and secure components can't reach the encryption they need. Constructing with data runs the import before step 2, which breaks both.

The `core` parameter is what makes this work, so every factory method takes one, and every caller that has one passes it.

> **`data` and `core` are optional, and default to null.** In a language with required parameters, declare them as optional rather than forcing callers to invent values.
>
> The case that needs this is [Errors](NewgroundsIO.Errors)`.getError()`, which builds an `Error` model as `CreateObject("Error", null, null)`. `Errors` is a **static** class, so it has no instance and no way to get hold of a `core`. That's fine here, because an `Error` model has no nested objects and never needs one to build children. It's the one deliberate exception to "every caller passes it", so don't thread a `core` into a static class just to satisfy the rule.

### Match on the schema name, case-insensitively

Two rules that are easy to miss:

- **Look up by the schema name, not the emitted class name.** These two differ anywhere a schema name collides with something built into your language. The schema type `Error` gets emitted under a different class name in most ports, like `NgioError`, but it's still requested as `"Error"`, and still reports its `objectName` as `"Error"`.
- **Normalize case before matching.** Callers pass `"getDateTime"` for a component whose class is `getDatetime`, and both have to resolve.

### Usage Examples
- Response parsing builds result models from JSON data
- `castToExpectedType` builds every nested object and every `array-of-X` element
- `Core.callComponent` builds a component from a `"Scope.method"` string
- `importFromObject` builds a throwaway default instance to read absent-property defaults from
- [AppState](NewgroundsIO.AppState) builds the components it queues for `loadData`

---

## Special Objects

These **object** models require special handling beyond the standard [BaseObject](NewgroundsIO.BaseObject) implementation:

### Execute Model

The Execute object is used to format any component data being sent to the server. This object is responsible for wrapping component instances into the format expected by the Newgrounds.io API server.

#### Special Properties
`componentModel`
- **Description**: Reference to the component this Execute wraps
- **Type**: Any [BaseComponent](NewgroundsIO.BaseComponent) model
- **Notes**: Internal. It's held onto so the component can be read again at send time, for reasons covered in the encryption timing note below.

`component`
- **Description**: The name of the component being executed (e.g., "Medal.unlock")
- **Type**: String
- **Derived From**: Set by `setComponent()` from the component's `objectName`, which is the full "Scope.method" path the gateway routes on

`parameters`
- **Description**: The parameters to execute the component with
- **Type**: Object or Dictionary
- **Derived From**: Set by `setComponent()` from the component's serialized form

`secure`
- **Description**: Encrypted string containing the component and its parameters, used when `component.isSecure` is true
- **Type**: String
- **Derived From**: Produced at **send** time, not here. See below.

#### Special Methods

##### setComponent(componentModel)

**Purpose**: Attaches a component model instance and records what needs to be sent.

**Parameters**:
`componentModel`
- **Description**: A component model instance with all required properties set
- **Type**: Any [BaseComponent](NewgroundsIO.BaseComponent) model
- **Required**

**Returns**: Nothing.

**Behavior**:
- Store reference to `componentModel`
- Store `componentModel.objectName` as the `component` property
- Store the component's serialized properties as the `parameters` property
- **Do not encrypt here**, even when `componentModel.isSecure` is true

##### Encryption happens at send time, not at queue time

This one is worth spelling out, because encrypting inside `setComponent()` feels natural and is wrong.

Components can be **queued**. `queueComponent()` wraps a component in an Execute and holds onto it, and `executeQueue()` sends the batch later. Encrypting during `setComponent()` freezes the parameters at the moment of queueing, so any change made to the component between queueing and sending gets silently discarded. The plaintext `parameters` update, the already-encrypted `secure` blob doesn't, and the server acts on the stale values.

So `setComponent()` records the component and its parameters, and the request serializer does the encrypting, reading the component again at that point. As a bonus, this keeps `Execute` from needing an encryption dependency at all.

There's a second payoff if your platform's crypto is **asynchronous**, as it is with a browser's `crypto.subtle`. Because encryption stays confined to the send path, and the send path is already async, an async cipher drops in without restructuring anything. `setComponent()` stays synchronous, and nothing waits on a promise. See [Core](NewgroundsIO.Core#encryptdatatext).

---

### Result Model

While the JSON schema includes a generic Result model definition, it's not intended to be instantiated directly. Instead, use the specific result model that corresponds to each component (e.g., `Medal.unlock` returns `NewgroundsIO.models.results.Medal.unlockResult`).

All result models extend [BaseResult](NewgroundsIO.BaseResult) and inherit the `success` and `error` properties.

Do not generate this model. **BaseResult** already serves its purpose.

---

### Response Model

The Response object contains results from executed components and must handle mixed types, automatic result model instantiation, and app state updates.

#### Additional Properties

`core`
- **Description**: Reference to the Core instance
- **Type**: NewgroundsIO.Core
- **Required**: true
- **Purpose**: Needed to access appState for updating cached data

#### Mixed Type Handling for result

The `result` property can hold either a single value or an array or list of them. Follow the Mixed Type Handling pattern:

**Properties to create**:
- `result` - Stores a single [BaseResult](NewgroundsIO.BaseResult) instance
- `resultList` - Stores an array or list of [BaseResult](NewgroundsIO.BaseResult) instances

**Setters**:

`setResult(value)`
- Set `result` to the provided [BaseResult](NewgroundsIO.BaseResult) instance
- Set `resultList` to null/empty

`setResultList(values)`
- Set `resultList` to the provided array or list of [BaseResult](NewgroundsIO.BaseResult) instances
- Set `result` to null

**Helpers**:

`resultIsList()`
- Returns: Boolean - true if using list format, false if using single value
- Behavior: Check if `resultList` is not null/empty

`getResult()`
- Returns: Single [BaseResult](NewgroundsIO.BaseResult) instance or null

`getResultList()`
- Returns: Array or list of [BaseResult](NewgroundsIO.BaseResult) instances, or null

#### Response parsing lives outside the model

Turning a raw server response into a populated Response is **not** an `importFromObject()` override. It's a separate job with a required order of operations, and it belongs in [HttpResponseHelper](NewgroundsIO.HttpResponseHelper). See [Where serialization lives](#where-serialization-lives) below.

Since the order matters, here it is as a sequence:

1. **Remove `result` from the input before the base import runs.** The base import would try to cast raw result payloads as ordinary properties and fail on them.
2. **Run the base import** for the standard properties.
3. **Build the typed result models.** Start with an empty array or list. For each entry, read its component name, ask the object factory for the matching result model, import the entry into it, hand it to `appState.setValueFromResult()` so cached state stays in sync (unless `appState.isStaleSessionResult()` says it belongs to a session the app no longer holds), and append it. Afterwards, call `setResultList()` with the finished array or list, or `setResult()` with the single model when the response carried just one value.
4. **Push a response-level error down into any result that doesn't have one.** A transport-level failure produces a response error and results with empty `error` slots. Without this step, callers that only check the result see no error at all.

Step 4 has to run **after** step 2, so that it copies the typed Error model instead of the raw object or dictionary it came from.

If the response can't be imported at all, produce an `INVALID_RESPONSE` error (code 505) rather than returning a half-built model.

**Notes**:
- Handle an unrecognized component name gracefully. The factory returns null, which isn't a crash
- `appState.setValueFromResult()` is what keeps local cached data synchronized with server responses. Skip it and medals, scoreboards, and save slots silently never update

#### toObject() Override

Response *does* override one serialization method, and it is `toObject()`, not `prepareForJson()`.

**Purpose**: Emit the `result` property in the correct shape, since it may hold either a single result or an array or list of them.

**Behavior**:
- Get the base object from the parent's `toObject()`
- If `resultIsList()` is true, set `result` to the serialized `resultList`
- Else if `result` is not null, set `result` to the serialized `result`
- Return the object

**Why `toObject()` and not `prepareForJson()`:** `prepareForJson()` is defined as `toObject(true, true)`. Override the outer one and the inner one is still wrong, so anything calling `toObject()` directly gets the unfixed shape. That includes a parent model serializing this one as a nested value. Override the method that does the work.

This is format selection, not serialization logic, which is why it stays on the model.

---

## Where serialization lives

Models are declarative. They hold properties, identity members, and validation. **They don't build requests, encrypt anything, or parse responses.** That work lives in two dedicated helpers alongside `Core`:

| Job | Where it lives |
|---|---|
| Building the gateway request object | [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) |
| Serializing an Execute, including encryption | [HttpRequestHelper](NewgroundsIO.HttpRequestHelper) |
| Parsing a raw response into typed results | [HttpResponseHelper](NewgroundsIO.HttpResponseHelper) |
| Selecting the output shape for a mixed-type property | the model (`Response.toObject()`) |

So `Execute`, `Request`, and `Response` have **no** `prepareForJson()` or `importFromObject()` overrides. They carry only genuine model methods: `setComponent`, `setExecute`, `getExecute`, `executeIsList`, `setResult`, `getResult`, and `resultIsList`. Each helper's own page has the full behavioral spec, covering its method signatures, the payload inclusion table, the required four-step response order, and the port-by-port variations.

**Why:** request building needs the encryption key, the app id, the debug flag, and the session id, all of which live on `Core`. Reaching for those from inside a model means every model has to know about `Core`'s internals, and it makes the encryption timing problem described under `setComponent()` a lot easier to get wrong. Keeping the wire format in one place also means there's one file to look at when the gateway protocol changes, instead of three models that all have to keep agreeing with each other.

If your platform makes a different structure clearly better, that's a defensible deviation. Just make it deliberately, and keep all of it in one place either way.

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

#### Custom Property: preauthenticatedId

**Important**: Like `verified`, this is **not** part of any component result. Add it to your Session model implementation.

**Type**: String  
**Purpose**: Holds a session ID that arrived from outside the app, by way of a URL query parameter, a launch argument, or a FlashVar, rather than from a session this app started itself.  
**Default Value**: `""`, an empty string rather than null, because `isPreauthenticated()` reads its length

**When to set**:
- Set when a session ID is found in the launch environment, **alongside** setting `id` to the same value. Both are set; they are not alternatives.
- Reset to `""` when `clearSessionData()` is called

**Why it exists:** when a game is embedded on Newgrounds, the page hands it a session for a player who is already signed in. That session shouldn't prompt for a login, and it shouldn't be thrown away on sign-out the way an app-created session is. Keeping the original id in a second property is what lets you tell the difference later on. `id` changes over the life of a session, so comparing against it wouldn't work.

Make both properties **public**. Session state gets read and written from outside the model: [AppState](NewgroundsIO.AppState) sets `verified` from a successful `App.checkSession` or `App.startSession` result, and reads both when it decides on a session status.

#### isPreauthenticated()

**Purpose**: Reports whether this session came from the launch environment rather than being started by the app.

**Returns**: Boolean

**Behavior**:
- Return true if `preauthenticatedId` is non-empty **and** equals the current `id`
- Otherwise return false

Comparing the two matters. Once the app starts its own session, `id` changes, and this correctly stops reporting true even though `preauthenticatedId` still holds the original value.

This is what decides whether to show a login prompt at all, since a preauthenticated session belongs to a player who is already signed in.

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
- Set `preauthenticatedId` to `""`

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState)**`.getSessionStatus()` when a session expires or is cancelled, and by **[AppState](NewgroundsIO.AppState)**`.clearSession()` when logging out. It does NOT delete the session. It just clears the user authentication data, and leaves the session structure intact.

---

### How the object-model wrapper methods call the API

All of the wrapper methods below (`Medal.unlock()`, `SaveSlot.clearData()`, `SaveSlot.saveData()`,
`ScoreBoard.getScores()`, `ScoreBoard.postScore()`) share one shape. Rather than building a
component model directly, they go through
**[core](NewgroundsIO.Core)**`.callComponent(componentPath, componentParams, handler, thisArg, callbackParams)`:

```
methodName(callback, thisArg):
    callbackParams = { callback: callback, thisArg: thisArg }
    if core is set:
        core.callComponent("Scope.method", { ...properties... }, this.onSomething, this, callbackParams)
```

Both `componentParams` (the `{ ...properties... }` argument) and `callbackParams` are ordinary
objects or dictionaries that you create empty and then fill in. There's no special type involved.
`componentParams` carries the values the component needs, like an `id` or a `data` string.
`callbackParams` is just a two-key container holding the developer's `callback` and their
`thisArg`, so the private handler can find them again once the response comes back. Where the
steps below say "box ... into a `callbackParams` object", they mean exactly
`{ callback: callback, thisArg: thisArg }`.

Three reasons this matters, and why you can't just substitute
`executeComponent(component, callback)`:

1. **The object models must not import component classes.** Taking the path as a string is what
   keeps `Medal` from depending on `models.components.Medal.unlock`, which would make the model
   layer circular.
2. **The handler needs its own scope.** These methods hand `callComponent` a *private method of
   the model*, like `this.onUnlock`, which has to run with the model as its scope so it can
   update `unlocked`, `medal_score`, and so on. That's what `thisArg` provides.
3. **The developer's callback has to survive the round trip.** It gets boxed into
   `callbackParams` and handed back to the private handler, which unboxes it and invokes it
   once the model has been updated.

A two-argument `executeComponent(component, callback)` has nowhere to put the scope or the
developer's callback, so the model would have no way to update itself before notifying the caller.

> **The handler receives a `Response`, not a result.** Its signature is
> `handler(response, callbackParams)`. Get the result via `response.getResult()`.

---

### Every write method refuses foreign objects

Models returned by a cross-app read carry `foreignAppId` (see
**[BaseObject](NewgroundsIO.BaseObject)**). Cross-app access is **read-only**, since no component
that writes accepts an `app_id`, so every write method starts by calling
`assertNotForeign(action, consequence)`, which throws when the object came from another app.

| Method | Guarded | Why |
|---|---|---|
| `Medal.unlock` | **Yes** | Would send a foreign medal id against this app, giving error 202 |
| `ScoreBoard.postScore` | **Yes** | Would send a foreign board id against this app, giving error 203 |
| `SaveSlot.saveData` | **Yes** | See below. This one succeeds |
| `SaveSlot.saveDataRaw` | **Yes** | Same, at the level below `saveData` |
| `SaveSlot.clearData` | **Yes** | Same, destructively |
| `SaveSlot.loadDataRaw` | No | Reads an absolute URL or the local copy, so it needs no app context |
| `ScoreBoard.getScores` | No | Forwards `app_id` instead, covered below |

Guard at the **top** of each method, before any work happens and before anything is sent, so the
mistake surfaces at the call site. `saveData` is guarded as well as `saveDataRaw`, so that the
error names the method the caller actually used, and so a large object doesn't get encoded before
the call fails.

> **The `SaveSlot` guards are not optional.** Medal and scoreboard ids are globally unique, so an
> unguarded write to one just gets *rejected*: confusing, but harmless. `SaveSlot.id` is a per-app
> **slot number**, and every app has a slot 1. So an unguarded write through a foreign slot
> **succeeds**, and quietly overwrites the player's own save. A port that skips this check has a
> data-loss bug, not a missing nicety.

**`ScoreBoard.getScores` forwards instead of refusing.** A board loaded from another app keeps
reading from that app, so when `isForeign()` is true, set `componentParams.app_id` to
`foreignAppId`. Without that, the gateway looks the board id up against *this* app and rejects it.

Every other filter still applies unchanged, **including `social`**, so don't gate that one on
`isForeign()`. The friends list is a site-wide relation rather than a per-app one, so "me and my
friends" means the same thing on another app's board. A social leaderboard shared across a series
of games is one of the main things cross-app reads are for.

---

### Medal Model

#### unlock(callback, thisArg)
**Purpose**: Convenience wrapper for executing the Medal.unlock component using this medal's ID.

**Parameters**:
`callback`
- **Signature**: `callback(medal, error)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`medal`
- **Description**: This medal, with `unlocked` updated to reflect the server's answer. It's always the same instance the method was called on, and it's never null, including on failure.
- **Type**: `NewgroundsIO.models.objects.Medal`
- **Required**

`error`
- **Description**: An error object if the unlock failed, or null if it succeeded. **This is the only reliable success signal**, since `medal` comes back non-null either way.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Guard with `assertNotForeign()` (see **Every write method refuses foreign objects** above)
- If `core` is set:
  - Remember the current session id as `sentSessionId`
  - Hand this medal's id to the core's [MedalUnlockQueue](NewgroundsIO.MedalUnlockQueue) `unlock()` method
- When the queue reports the outcome:
  - Work out whether the unlock actually succeeded, using **Detecting a failed unlock** below
  - Set this medal's `unlocked` to true **only if there was no error, and the current session id still matches `sentSessionId`**
  - Invoke the developer's callback as `callback(medal, error)`, where `error` is null on success

> **Check the session before setting the flag.** If the player signs out while the unlock is in
> flight, the answer that comes back is about them. This medal object now describes whoever is
> playing next, who hasn't earned it. The unlock did happen, so the callback still gets a null
> `error`; only the flag stays as it is.

> **Send it through the queue, not straight to the component.** The queue records the id before
> the request goes out and keeps it until the gateway rules on it, so an unlock survives a dropped
> connection or a tab closed mid-request. Calling `CloudSave`-style straight through
> **[core](NewgroundsIO.Core)**`.callComponent("Medal.unlock", ...)` would work, and would lose
> any unlock whose response never arrived. The queue sends immediately, so nothing is delayed by
> going through it.

**Do not short-circuit when `unlocked` is already true.** Always call the server, so the callback
contract stays the same every time: `(medal, error)`, with the same medal instance in the first
slot on both success and failure.

#### Detecting a failed unlock:

A rejected unlock can surface at **either of two levels**, and you have to check both:

1. **The request failed.** There's no response, or the response's `success` is not true. That's a
   network failure, a gateway error, or a malformed reply.
2. **The request succeeded but the component didn't.** The response's `success` is true while the
   *result's* `success` is false. That's an unknown medal ID, no session, or a medal that isn't
   owned by this app.

Checking only the first is the easy mistake to make, which is why it's worth stating outright.
The gateway returns HTTP success for a component that failed, so a library that trusts the outer
flag on its own reports every rejected unlock as a success.

Resolve both into a single `error` value: the result's error if it has one, the response's error
otherwise, and a freshly created error if neither one carries any detail.

> **Do not mark the medal unlocked unless the server accepted it.** It's tempting to set
> `unlocked = true` as soon as a response arrives, but that leaves the medal permanently showing
> as earned after a failure, and the local flag never corrects itself... a rejected unlock returns
> no medal object, so nothing comes along later to overwrite it.
>
> The same reasoning applies to anything downstream. A medal-popup component driven by this
> callback shouldn't announce an unlock it didn't get, so guard on `error` before you queue the
> notification.

> **Why `error` gets the second slot, and not the new point total.** Every wrapper callback in the
> library is `(value, error)`, and this one has an obvious competing candidate in `medal_score`.
> The point total isn't lost by leaving it out: AppState updates it from this very same result, so
> it's available from `NGIO.getMedalScore()` the moment the callback fires. A score can be
> reported that way and an error can't, so the error takes the slot.

---

#### clearSessionData()

**Purpose**: Clears session-specific data to return the medal to its unauthenticated state.

**Returns**: Nothing

**Behavior**:
- Set `unlocked` to false

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState)**`.onSessionCleared()` when the user's session expires or is cleared. It resets the medal to reflect only server-defined state, not user-specific unlock status.

---

### SaveSlot Model

#### Custom Property: source

**Important**: The `source` property is NOT part of any component result from the server. You must
add it as a custom property to your SaveSlot model implementation, and it must **stay out of
`propertyNames`**. That list drives `toObject()`, and a model's `toObject()` output becomes the
request payload, so listing it there ships it to the gateway as a parameter no component accepts.

**Type**: String, one of `"cloud"`, `"local"`, or `"conflict"`
**Purpose**: Names which of the two copies of this slot you are currently looking at, or that the
two copies are in conflict.
**Default Value**: `"cloud"`

**When to set**:
- Leave it at `"cloud"`. Slots are cloud-primary, and a slot built from a `CloudSave` result is
  describing the cloud copy.
- Set to `"local"` when [AppState](NewgroundsIO.AppState)'s merge finds the locally mirrored copy
  is the fresher of the two and the cloud slot is empty, and picks it.
- Set to `"conflict"` when the merge finds the local copy is fresher but the cloud slot holds a
  save too. The slot keeps the cloud copy's fields. See **Conflicts** under
  [AppState](NewgroundsIO.AppState)'s **Save slot local fallback**.
- Set to `"local"` when a save or clear reaches local storage but not the cloud.
- Set back to `"cloud"` when a save or clear round-trips to the cloud successfully, when
  `keepCloud()` resolves a conflict, and in `clearSessionData()`.

**Why it exists:** a save slot is intended to be stored on the cloud, with a local fallback
protecting it from network loss and server outages. The cloud copy is the primary one and the
local copy is a safety net, so at any given moment a slot is describing one or the other, and
this property is what says which. A game reads it to show players whether a save has made it to
the cloud yet. Make it **public**: [AppState](NewgroundsIO.AppState) writes it during the merge,
and the game reads it.

**This is a requirement, not an optional nicety.** A port that leaves it out has no way to tell a
cloud-backed save from a local-only one, and the failure is silent: every slot looks cloud-backed,
including the ones that are not, and nobody notices until a player loses a save they thought was
safe. The merge itself is specified in [AppState](NewgroundsIO.AppState), under
**Save slot local fallback**.

#### hasData()

**Purpose**: Checks if this save slot contains any saved data.

**Returns**: Boolean

**Behavior**:
- If `source` is `"local"`, return true when `size` is greater than zero, false otherwise
- Otherwise return false if `url` is null, undefined, or empty string, and true otherwise

> **Why `url` alone is not the answer.** `url` describes the cloud copy, and a local-only slot has
> none, because there is nothing to fetch. Checking `url` by itself would report a save made while
> offline as an empty slot. When the slot is describing the local copy, its recorded size is what
> says whether data is there.

---

#### clearData(callback, thisArg)
**Purpose**: Clears all data from this save slot, local copy first and then the cloud.

**Parameters**:
`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The CloudSave.clearSlot result object
- **Type**: `NewgroundsIO.models.results.CloudSave.clearSlotResult` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Guard with `assertNotForeign()` (see **Every write method refuses foreign objects** above)
- Clear the local copy first, through [AppState](NewgroundsIO.AppState) `clearLocalSlotData()`, and remember whether that leg succeeded
- Box the caller's `callback`, `thisArg`, that local result, and the current owner from [AppState](NewgroundsIO.AppState) `getLocalSlotOwner()` into a `callbackParams` object, with no `data` (a clear has nothing to re-stamp)
- If `core` is set, call **[core](NewgroundsIO.Core)**`.callComponent("CloudSave.clearSlot", {id: this.id}, handler, this, callbackParams)`
- In the handler, update this slot from `response.getResult()`, resolve the outcome as described under `saveDataRaw()`, then invoke the developer's callback
- If `core` is not set there is nothing to send, so the local leg decides the outcome on its own

**Debug mode**: `CloudSave.clearSlot` never deletes anything in debug mode. The returned slot
describes the slot **as it actually stands on the server**, so it's still holding its existing
file, size, datetime, and url if it had one, rather than the empty shape a real clear would
have produced.

---

#### loadDataRaw(callback, thisArg)
**Purpose**: Downloads this slot's raw save data, from whichever copy the merge chose.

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
- If this slot was loaded from another app (`isForeign()`), skip every local-copy step below: fetch `url` and return what comes back. Another app's save must never land in this app's local copy of the same slot number
- Note the current owner from [AppState](NewgroundsIO.AppState) `getLocalSlotOwner()`
- If `source` is `"local"` or `"conflict"`, read the local copy through [AppState](NewgroundsIO.AppState) `readLocalSlotData()`. If there is one, call the callback with (localData, null) and return
- Check if `hasData()` is false
  - If yes: Create error object indicating no data available
  - Call callback with (null, errorObject) and return
- Make HTTP GET request to the `url` property
- On success:
  - If the owner hasn't changed, write the data through to the local copy with `writeLocalSlotData()`, **stamped with this slot's own `datetime`** rather than the current time
  - Call callback with (responseText, null)
- On failure:
  - If the owner hasn't changed and a local copy exists, call the callback with (localData, null). The cloud was the fresher copy, but the fetch itself failed, so degrade to what is on hand rather than failing the whole load
  - Otherwise call callback with (null, errorObject)

> **Consult `source`, do not work freshness out again here.** `source` is the record of which copy
> won the merge, and it is the same property a game reads to draw its cloud badge. Recomputing
> freshness independently is how a row ends up showing a cloud badge while loading quietly reads
> the local copy.

> **Stamp the write-through cache with the cloud's datetime.** Stamp it with the current time and
> the cached copy looks newer than the cloud copy it was just taken from, so the next merge flips
> the slot to local for no reason at all.

> **Check the owner before touching the local copy.** The fetch is asynchronous, and the player
> can sign out or change while it's out. Caching player A's data after player B signed in would
> put A's save in B's local copies.

---

#### loadData(callback, thisArg)
**Purpose**: Downloads and decodes data from this save slot.

**Parameters**:
`callback`
- **Signature**: `callback(decodedData, error)`
- **Type**: Function
- **Required**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`decodedData`
- **Description**: The decoded data object or dictionary from the save slot
- **Type**: Object or Dictionary, or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Call `loadDataRaw()` with internal callback
- On success:
  - Try to decode raw data (JSON.parse or platform equivalent)
  - Call callback with (decodedData, null)
- On failure:
  - Call callback with (null, error)

---

#### saveDataRaw(data, callback, thisArg)
**Purpose**: Saves raw string data to this save slot, local copy first and then the cloud.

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
- **Type**: `NewgroundsIO.models.results.CloudSave.setDataResult` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Guard with `assertNotForeign()` (see **Every write method refuses foreign objects** above)
- Write the local copy first, through [AppState](NewgroundsIO.AppState) `writeLocalSlotData()`, and remember whether that leg succeeded
- Box the caller's `callback`, `thisArg`, that local result, `data`, and the current owner from [AppState](NewgroundsIO.AppState) `getLocalSlotOwner()` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core)**`.callComponent("CloudSave.setData", {id: this.id, data: data}, handler, this, callbackParams)`
- In the handler:
  - Update this slot from `response.getResult()`
  - Work out whether the write actually succeeded. It can fail at either of two levels, and both have to be checked: the request failed (no response, or the response's `success` is not true), or the request succeeded while the *result's* `success` is false. The gateway returns HTTP success for a component that failed, so trusting the outer flag alone reports every rejected write as a success
  - If it succeeded, set `source` to `"cloud"`. The cloud copy is canonical again
    - If the result's `slot` has a `datetime` and the owner hasn't changed, write `data` to the local copy again, stamped with that `datetime`
  - If it failed **but the local leg succeeded**, report success anyway. If the owner hasn't changed, call `describeLocalCopy()`, so the slot describes the save just made and its `source` is `"local"`. If the owner has changed, leave the slot alone: the local copy now current isn't theirs
  - Invoke the developer's callback
- If `core` is not set there is nothing to send, so the local leg decides the outcome on its own

> **A save that only reached local storage is still a save.** Reporting it as a failure tells the
> player their progress was lost when it is sitting right there on their machine, and it will
> reach the cloud on their next explicit save. Fail only when neither leg landed. Flagging it
> through `source` is what lets a game show that the save is not cloud-backed yet without
> pretending it does not exist.

> **Never push a fresher local copy to the cloud on its own.** Sync is passive. A local copy
> reaches the cloud on the player's next explicit save, or through `keepLocal()`, and nowhere else.

> **Re-stamp the local copy once the cloud accepts it.** It was stamped with the device's clock. If
> that runs ahead of the server's, the local copy would look newer than an identical cloud copy,
> and the next merge would report a conflict over two copies of the same save.

**Debug mode**: `CloudSave.setData` validates the payload but never writes it. The returned slot
describes the slot **as it actually stands on the server**: the real size, datetime, and url of an
earlier save if one exists there, or the empty shape if the slot has never been saved to. It does
**not** describe the data you just sent, so don't expect the returned size to match the length of
`data`. See `clearData()` above for the same rule applied to `CloudSave.clearSlot`, and `postScore()`
under ScoreBoard for a component with the opposite debug contract.

---

#### saveData(dataObject, callback, thisArg)
**Purpose**: Encodes and saves structured data to this save slot.

**Parameters**:
`dataObject`
- **Description**: The data to encode and save
- **Type**: Object, Dictionary, or Structure
- **Required**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The CloudSave.setData result object
- **Type**: `NewgroundsIO.models.results.CloudSave.setDataResult` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Guard with `assertNotForeign()`, so the error names the method the caller actually used and a large object is not encoded before the call fails
- Convert dataObject to JSON string (or platform equivalent)
- Call `saveDataRaw(jsonString, callback)`

---

#### clearSessionData()

**Purpose**: Clears session-specific data to return the save slot to its unauthenticated state.

**Returns**: Nothing

**Behavior**:
- Set `datetime` to null
- Set `timestamp` to 0
- Set `size` to 0
- Set `url` to null
- Set `source` to `"cloud"`

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState)**`.onSessionCleared()` when the user's session expires or is cleared. It clears user-specific save slot data while keeping the slot structure intact.

> **Why `source` is reset too.** A local copy belongs to the player who wrote it. Once they sign
> out, the copy this slot may have been describing is theirs, not the next player's, and it stays
> in their own local copies for when they come back. The next merge works out the new owner's
> `source`.

---

#### getLocalCopy()

**Purpose**: Describes the current player's local copy of this slot (or the guest's, when nobody
is signed in).

**Returns**: An object with the copy's `size` and `datetime`, or null if there is no local copy

**Behavior**:
- If `core` or its `appState` isn't set, or this slot was loaded from another app, return null
- Otherwise return [AppState](NewgroundsIO.AppState) `getLocalSlotEntry(this.id)`

> A slot in conflict describes its **cloud** copy in its own fields. This is how a game shows the
> player the local one, so they can choose between the two.

---

#### describeLocalCopy()

**Purpose**: Makes this slot describe its local copy, after a save or clear that landed locally and
nowhere else.

**Returns**: Nothing

**Behavior**:
- Get the local copy from `getLocalCopy()`
- If there is one, set `size` and `datetime` from it, and `timestamp` to that datetime as a unix timestamp, or 0 if it won't parse
- If there isn't (after a clear), set `size` to 0, `datetime` to null, and `timestamp` to 0
- Set `url` to null. A local copy has nothing to fetch
- Set `source` to `"local"`

> **Why the fields change, not just `source`.** Without this the slot keeps describing itself as it
> was before the write. A first save made offline would still report no data from `hasData()`, and
> a clear would still report the old save, until the next slot list merge. This sets the same
> fields that merge would, so a game reading the slot straight after the callback sees the save the
> player just made.

---

#### keepLocal(callback, thisArg)

**Purpose**: Resolves a conflict in favour of the local copy, by saving it to the cloud and
replacing the cloud copy.

**Parameters**:
`callback`
- **Signature**: `callback(result, error)`, the same as `saveDataRaw()`'s
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Behavior**:
- If `source` isn't `"conflict"`, or [AppState](NewgroundsIO.AppState) `readLocalSlotData()` finds no local copy, call the callback with (null, errorObject) and change nothing
- Otherwise call `saveDataRaw(localData, callback, thisArg)`. It's an ordinary save, and follows every rule `saveDataRaw()` does

---

#### keepCloud()

**Purpose**: Resolves a conflict in favour of the cloud copy, by dropping the local one. Nothing is
sent.

**Returns**: Boolean. True if the local copy was dropped. False, with nothing changed, if this slot
isn't in conflict or the drop failed.

**Behavior**:
- If `source` isn't `"conflict"`, or `core` or its `appState` isn't set, return false
- Drop the local copy through [AppState](NewgroundsIO.AppState) `clearLocalSlotData()`. If that fails, return false
- Set `source` to `"cloud"` and return true

> **Never resolve a conflict for the player, and never show UI from the library.** Both copies are
> saves the player made. Report the conflict and let the game ask, and tell the player that
> keeping the local copy replaces the one in the cloud.

---

### ScoreBoard Model

#### getScores(filters, callback, thisArg)
**Purpose**: Retrieves scores from this scoreboard with optional filtering.

**Parameters**:
`filters`
- **Description**: Object or dictionary containing filter parameters (period, social, skip, limit, user, tag)
- **Type**: Object or Dictionary
- **Optional**

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`scores`
- **Description**: The array or list of Score models from the result, or null if the request failed
- **Type**: Array or List of `NewgroundsIO.models.objects.Score`, or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

> The callback receives the **scores**, not the raw result wrapper, because the list is what
> callers actually want. It's still `(value, error)` like every other wrapper callback, and
> `error` is the success signal. Resolve that from both levels before calling back: the request
> can fail, or it can succeed while the component result reports a failure. When it did fail,
> pass `null` for `scores` rather than reaching into a result that isn't there.

**The filters**

`filters` is a loose bag of options, not a model, and the mapping from it to component parameters is not one-to-one. Each entry below is a real rule, and skipping any of them produces subtly wrong scoreboard behavior.

| Filter key | Type | Default | Rule |
|---|---|---|---|
| `period` | String | `'D'` | Passed through. `'D'` means daily, and you apply that default rather than omitting the parameter |
| `limit` | Number | `10` | **Throws** if below 1 or above 100. The server clamps to that range, and the library fails loudly instead. Covered below |
| `skip` | Number | `0` | Passed through, for pagination. Not bounded, covered below |
| `social` | Boolean | *(omitted)* | Only applied when true **and** `core.hasSession()` is true. Silently dropped otherwise |
| `tag` | String | *(omitted)* | Passed through when non-null, **byte-for-byte**. See [Tags are lookup keys](#tags-are-lookup-keys) |
| `user_id` | Number | *(omitted)* | Sent as `user`. Throws if not a number |
| `user_name` | String | *(omitted)* | Sent as `user`. Throws if not a string |
| `user` | User model or object with `id` | *(omitted)* | Sends its `id` as `user`. Throws otherwise |

**The three user filters collapse onto one parameter.** `user_id`, `user_name`, and `user` are three input forms for the same thing, since the component takes a single `user` value. Check them in exactly that order and stop at the first one you find. Don't merge them, and don't let a later one overwrite an earlier one.

**Why `social` is conditional:** a friends-only board doesn't mean anything without knowing who "you" are, so sending it unauthenticated asks the server a question it can't answer. Dropping it quietly is deliberate, because that degrades to the global board instead of failing.

**Why `limit` throws instead of clamping:** a board can hold far more than 100 scores, so an unchecked request for 500 comes back short with nothing to indicate the rest were never considered. That looks exactly like a board that only has 100 entries in it. Throwing at the call site turns a wrong result into an immediate, obvious error.

> On a board holding more than 100 scores, `limit: 500` returns exactly 100 rows and reports back
> `limit: 100`, while `limit: 0` reports `limit: 1`. (A smaller board can't show you this, since
> "at most 100" is satisfied either way.)

> **Match the server's bounds, but not its behavior.** Use the same 1 to 100 range the gateway
> clamps to, and fail instead of clamping. The values agree, and the reaction deliberately doesn't.

**`skip` is not bounded, and pagination is not capped.** Boards can hold an unlimited number of rows, so `skip: 500` is a legitimate request that returns real scores. Pass `skip` through untouched. The 1-to-100 rule applies to page *size* only, and never to how far into the list you can page.

**Behavior**:
- Start `componentParams` empty
- Apply the filter rules above, in the order listed, to fill it
- Add this scoreboard's `id` to `componentParams`
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core)**`.callComponent("ScoreBoard.getScores", componentParams, this.onScoresLoaded, this, callbackParams)`
- In `onScoresLoaded(response, callbackParams)`, read the scores from `response.getResult()`, then invoke the developer's callback as `callback(scores, error)`

Note that `callComponent` builds the component instance from the name, so you don't construct one here.

---

#### postScore(value, tag, callback, thisArg)
**Purpose**: Posts a new score to this scoreboard.

**Parameters**:
`value`
- **Description**: The numeric score value to post
- **Type**: Number
- **Required**
- **The server stores a 32-bit integer.** See [Score values are reshaped, not rejected](#score-values-are-reshaped-not-rejected) below

`tag`
- **Description**: Optional tag for categorizing the score
- **Type**: String
- **Optional**
- **Pass it through byte-for-byte.** See [Tags are lookup keys](#tags-are-lookup-keys) below

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Callback Parameters**:
`result`
- **Description**: The ScoreBoard.postScore result object
- **Type**: `NewgroundsIO.models.results.ScoreBoard.postScoreResult` or null
- **Required**

`error`
- **Description**: An error object if it failed, or null if it succeeded
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create an empty `componentParams` object or dictionary, then add this scoreboard's `id` and the provided `value` to it
- If a tag was provided, add `tag` to `componentParams`
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core)**`.callComponent("ScoreBoard.postScore", componentParams, this.onPostScore, this, callbackParams)`
- In `onPostScore(response, callbackParams)`, read the posted score from `response.getResult()`, then invoke the developer's callback

**Debug mode**: nothing gets written. No score is earned, no personal best is archived, and the
board isn't flagged as used. But the returned `Score` carries the **hypothetical** value the post
*would* have scored, which on an incremental board is the running total the player would have
ended up with. It is not the board's actual current state. That's the opposite of `CloudSave`'s
debug contract above, where `saveData()` and `clearData()` mirror real current state rather than a
hypothetical result, so don't assume the two components behave the same way under debug mode.

---

#### Score values are reshaped, not rejected

The gateway stores a **32-bit integer**. Anything else gets adjusted **silently**, and the post
still succeeds:

| You post | The server stores |
|---|---|
| `1.9` | `1`, truncated **toward zero**, so not rounded and not floored |
| `-1.9` | `-1`, same rule, which means it rounds *up* for negatives |
| `5000000000` | `2147483647`, clamped to the ceiling |
| `-5000000000` | `-2147483648`, clamped to the floor |

None of that surfaces as an error, and the result carries the adjusted value. A game that scores in
milliseconds, or accumulates a running total across sessions, can cross that ceiling and then find
**every subsequent score is identical**. The scoreboard just stops moving, and nothing explains why.

**If you're writing a port, don't round or range-check on the caller's behalf.**

> Document it, don't enforce it. This is the same reasoning as the tag rule below: the server is
> the authority on what it stores, and a port that invents its own limits disagrees with every
> other port, *and* with scores those games have already posted. Pass the developer's value through.
>
> If your language has an integer type, taking this parameter as a float anyway is the honest
> signature. The truncation belongs to the server, and a local cast just moves the surprise earlier
> without getting rid of it.
>
> When the exact stored number matters, read `value` back off the result. That's the only
> authoritative answer.

**If you're writing a game, round and range-check before posting.**

> Use `Math.round()`, or whatever your platform's equivalent is, if fractional scores are possible,
> and add a ceiling check if the score can grow without bound. Scaling a large score down, using
> centiseconds instead of milliseconds or thousands instead of units, is usually better than
> clamping at the top.
>
> `Score.value` has the same range on the way back, and `formatted_value` carries the display form
> configured in your scoreboard settings.

---

#### Tags are lookup keys

A tag is not a display string. Its whole purpose is to be **matched**: you attach one with
`postScore`, and later hand the same string to `getScores` to filter on it. The API description
says as much: *"An optional tag that can be used to filter scores via ScoreBoard.getScores."*

That makes it a key, and keys have requirements that display text doesn't.

**If you're writing a port, pass it through untouched.**

> Do **not** validate, reject, normalize, case-fold, trim, or otherwise transform the tag. Send
> exactly the string the developer gave you. Games published over many years already use whatever
> they use, and a library that "helpfully" cleans up a tag would stop those games from matching
> their own existing scores. There's no enforcement anywhere in the stack, and adding some in one
> port would make that port silently incompatible with every other one.
>
> The only tag handling your library should do is *omit the parameter if the string is empty.*
> That's the whole rule.

**If you're writing a game, keep tags in ASCII.**

The recommended shape is a slug, drawn from `[A-Za-z0-9_.:-]`. Things like `level-3`, `hard`, or
`speedrun_any`. Nothing stops you from using more than that, but matching stops being dependable
outside it, and both of the ways it breaks are silent... you get an empty result set rather than
an error.

**Two things go wrong outside ASCII.**

*Normalization.* The character `é` can be the single code point U+00E9, or it can be `e` followed
by the combining accent U+0301. The two look identical in every editor, and they are different
strings. Tag a score from one toolchain, filter for it from another, and it will simply never
match. Nothing in the stack normalizes on your behalf, so both forms live on as distinct keys.

*Collation.* Matching is case-insensitive, and which characters count as "equal" beyond that is
decided by the collation of the column being compared. Different collations genuinely disagree
about non-ASCII characters. Within `[A-Za-z0-9]`, every collation in common use agrees exactly, so
an ASCII tag means the same thing everywhere. Outside it, equality becomes a property of the
storage rather than a property of your string.

Note that the case-insensitivity applies no matter the charset: **`Hard` and `hard` are the same
tag.** Don't rely on case to tell two tags apart.
