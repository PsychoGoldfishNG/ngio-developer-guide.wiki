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
- **[BaseObject](NewgroundsIO.BaseObject.md)**
- **[BaseComponent](NewgroundsIO.BaseComponent.md)**
- **[BaseResult](NewgroundsIO.BaseResult.md)**

### Extending BaseObject

Object models (User, Medal, Session, etc.) should extend **[BaseObject](NewgroundsIO.BaseObject.md)** and:
- Set `objectType` to "object"
- Set `objectName` to the model name (e.g., "User", "Medal")
- Define `propertyNames` array or list with all property names
- Define `requiredProperties` array or list with required property names
- Define `castTypes` object or dictionary mapping properties to their types
- Implement additional helper methods as needed (see Recommended Helper Methods section)

### Extending BaseComponent

Component models should extend **[BaseComponent](NewgroundsIO.BaseComponent.md)** and:
- Set `objectType` to "component"
- Set `objectName` to the full component path (e.g., "Medal.unlock")
- Set `isSecure` appropriately (typically true for components that modify user data)
- Set `requiresSession` appropriately (true when a session ID must be sent — **not** the same as needing a signed-in user)
- Set `requiresLogin` appropriately (true when a validated login is required; absent from the schema means false)
- Set `redirect` appropriately (typically true for components that launch in a new browser, such as all "Loader" components)
- Define all component-specific parameters as properties

### Extending BaseResult

Result models should extend **[BaseResult](NewgroundsIO.BaseResult.md)** and:
- Set `objectType` to "result"
- Set `objectName` to match the corresponding component (e.g., "Medal.unlock")
- Define all result-specific properties
- Inherit `success` and `error` properties from [BaseResult](NewgroundsIO.BaseResult.md)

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

1. **Generating Skeleton Files** - Creates generic template files (not tied to any specific programming language) for all core classes ([Core](NewgroundsIO.Core.md), [AppState](NewgroundsIO.AppState.md), [Errors](NewgroundsIO.Errors.md), [SessionStatus](NewgroundsIO.SessionStatus.md), and the three base classes) structured similarly to the .md documentation files in this guide. The [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) and [HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md) serialization helpers are included at the end of the `Core` skeleton; split them into their own files if that is more idiomatic for your language.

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
- `#User` → `NewgroundsIO.models.objects.User`
- `#Error` → `NewgroundsIO.models.objects.Error`
- `#Medal` → `NewgroundsIO.models.objects.Medal`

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

**No current generator derives conditional requiredness from either attribute
automatically.** A model built from a schema that uses `not_required_if`/`not_used_if` still
needs its `requiredProperties` generated as if the attribute weren't there — which, for
`Execute`'s `component`/`secure` pair, would be wrong either way (each one individually
looks required, but neither actually is on its own). The correct fix is a hand-written
`getPreflightError()` override on the model, added by the model's author, that enforces the
real rule directly — e.g. for `Execute`: `MISSING_PARAMETER` if neither `component` nor
`secure` is set, `INVALID_PARAMETER` if both are. Treat that as the canonical worked example
when a schema property uses either attribute.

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

4. **Override `toObject()`** — where the model owns its own output format:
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

`Request` is the exception to step 4: it needs **no** serialization override at all. Its payload is assembled by [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md), which reads these accessors directly — see [Where serialization lives](#where-serialization-lives). Implement the properties, setters and helpers; stop there.

This pattern ensures type safety in strongly-typed languages while maintaining flexibility for the API's mixed-type requirements.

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
- **Description**: Indicates a session ID must be included in the request envelope. Literally that, and nothing more.

`require_login`
- **Type**: Boolean
- **Optional**
- **Description**: Indicates a **validated login** is required, not merely a session ID. A guest session satisfies `require_session` and is still refused with 110 by these. It is *not* a parameter — nothing asks the caller to pass a user object, which is why the flag is not called `require_user`. Treat an absent flag as false, and never infer it from `require_session` — see [BaseComponent](NewgroundsIO.BaseComponent.md#getpreflighterror).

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
- All result models extend [BaseResult](NewgroundsIO.BaseResult.md) which provides `success` and `error` properties

---

## Object Factory Pattern

When processing server responses, you'll need to create instances of the correct model classes for result objects. An Object Factory is a centralized helper that maps object/component names to their corresponding model classes, making it easy to create the right type of model from JSON data (plain objects/dictionaries).

The factory is **not optional**, and it is not only for response parsing. It is the single place that turns a type *name* into an instance, and several parts of the library only ever have a name: `castToExpectedType` receives `"Medal"` as a runtime string, `Core.callComponent` receives `"Medal.unlock"` as a runtime string. Without a factory those have nothing to resolve with.

Since the factory is generated from the same schema as the models, it always covers exactly the types you built.

### Three methods, not one

Provide **three** entry points rather than a single generic one. Components and results are addressed by scope *and* method, and collapsing them into one dotted string means every caller has to reassemble a name the factory then has to take apart again.

| Method | Parameters | Example call |
|---|---|---|
| `CreateObject` | `name, data, core` | `CreateObject("Medal", medalData, core)` |
| `CreateComponent` | `component, method, data, core` | `CreateComponent("Medal", "unlock", null, core)` |
| `CreateResult` | `component, method, data, core` | `CreateResult("Medal", "unlock", resultData, core)` |

Each returns the model instance, or **null** if the name doesn't resolve. Callers must handle null — the object-model path in particular passes dotted names that deliberately have no match.

### The construction order is load-bearing

All three follow the same three steps, in this order:

1. **Construct with no arguments.**
2. **Assign `core`.**
3. **Import the data**, if any was given.

Do not accept the data in the constructor. `importFromObject` casts nested values by calling back into the factory, and that nested call needs `core` already set — otherwise the level below can't build *its* nested objects, and secure components can't reach the encryption they need. Constructing with data runs the import before step 2 and breaks both.

The `core` parameter is what makes this work, so every factory method takes it and every caller that has one passes it.

> **`data` and `core` are optional, and default to null.** In a language with required parameters, declare them that way rather than forcing callers to invent values.
>
> The case that needs this is [Errors](NewgroundsIO.Errors.md)`.getError()`, which builds an `Error` model as `CreateObject("Error", null, null)`. `Errors` is a **static** class — it has no instance and no way to obtain a `core`. That is fine, because an `Error` model has no nested objects, so it never needs one to build children. It is the one deliberate exception to "every caller passes it"; do not thread a `core` into a static class to satisfy the rule.

### Match on the schema name, case-insensitively

Two rules that are easy to miss:

- **Look up by the schema name, not the emitted class name.** These differ wherever a schema name collides with something built into your language. The schema type `Error` is emitted under a different class name in most ports (for example, `NgioError`), but it is still requested — and still reports its `objectName` — as `"Error"`.
- **Normalize case before matching.** Callers pass `"getDateTime"` for a component whose class is `getDatetime`, and both must resolve.

### Usage Examples
- Response parsing builds result models from JSON data
- `castToExpectedType` builds every nested object and every `array-of-X` element
- `Core.callComponent` builds a component from a `"Scope.method"` string
- `importFromObject` builds a throwaway default instance to read absent-property defaults from
- [AppState](NewgroundsIO.AppState.md) builds the components it queues for `loadData`

---

## Special Objects

These **object** models require special handling beyond the standard [BaseObject](NewgroundsIO.BaseObject.md) implementation:

### Execute Model

The Execute object is used to format any component data being sent to the server. This object is responsible for wrapping component instances into the format expected by the Newgrounds.io API server.

#### Special Properties
`componentModel`
- **Description**: Reference to the component this Execute wraps
- **Type**: Any [BaseComponent](NewgroundsIO.BaseComponent.md) model
- **Notes**: Internal. Held so the component can be read again at send time — see the encryption timing note below.

`component`
- **Description**: The name of the component being executed (e.g., "Medal.unlock")
- **Type**: String
- **Derived From**: Set by `setComponent()` from the component's `objectName` — the full "Scope.method" path the gateway routes on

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
- **Type**: Any [BaseComponent](NewgroundsIO.BaseComponent.md) model
- **Required**

**Returns**: Nothing.

**Behavior**:
- Store reference to `componentModel`
- Store `componentModel.objectName` as the `component` property
- Store the component's serialized properties as the `parameters` property
- **Do not encrypt here**, even when `componentModel.isSecure` is true

##### Encryption happens at send time, not at queue time

This is worth being explicit about, because encrypting inside `setComponent()` looks natural and is wrong.

Components can be **queued**. `queueComponent()` wraps a component in an Execute and holds it; `executeQueue()` sends the batch later. Encrypting during `setComponent()` freezes the parameters at the moment of queueing, so any change to the component between queueing and sending is silently discarded — the plaintext `parameters` update, the already-encrypted `secure` blob does not, and the server acts on the stale values.

So: `setComponent()` records the component and its parameters. The request serializer encrypts, reading the component again at that point. This also keeps `Execute` from needing an encryption dependency at all.

It has a second benefit worth knowing about if your platform's crypto is **asynchronous** — a browser's `crypto.subtle`, for instance. Because encryption is confined to the send path, and the send path is already async, an async cipher fits without restructuring anything. `setComponent()` stays synchronous and nothing waits on a promise. See [Core](NewgroundsIO.Core.md#encryptdatatext).

---

### Result Model

While the JSON schema includes a generic Result model definition, it's not intended to be instantiated directly. Instead, use the specific result model that corresponds to each component (e.g., `Medal.unlock` returns `NewgroundsIO.models.results.Medal.unlockResult`).

All result models extend [BaseResult](NewgroundsIO.BaseResult.md) and inherit the `success` and `error` properties.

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
- `result` - Stores a single [BaseResult](NewgroundsIO.BaseResult.md) instance
- `resultList` - Stores an array or list of [BaseResult](NewgroundsIO.BaseResult.md) instances

**Setters**:

`setResult(value)`
- Set `result` to the provided [BaseResult](NewgroundsIO.BaseResult.md) instance
- Set `resultList` to null/empty

`setResultList(values)`
- Set `resultList` to the provided array or list of [BaseResult](NewgroundsIO.BaseResult.md) instances
- Set `result` to null

**Helpers**:

`resultIsList()`
- Returns: Boolean - true if using list format, false if using single value
- Behavior: Check if `resultList` is not null/empty

`getResult()`
- Returns: Single [BaseResult](NewgroundsIO.BaseResult.md) instance or null

`getResultList()`
- Returns: Array or list of [BaseResult](NewgroundsIO.BaseResult.md) instances, or null

#### Response parsing lives outside the model

Turning a raw server response into a populated Response is **not** an `importFromObject()` override. It is a distinct job with a required order of operations, and it belongs in [HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md) — see [Where serialization lives](#where-serialization-lives) below.

The order matters, so it is worth stating as a sequence:

1. **Remove `result` from the input before the base import runs.** The base import would try to cast raw result payloads as ordinary properties and fail on them.
2. **Run the base import** for the standard properties.
3. **Build the typed result models.** Start with an empty array or list. For each entry, read its component name, ask the object factory for the matching result model, import the entry into it, hand it to `appState.setValueFromResult()` so cached state stays in sync, and append it. Afterwards call `setResultList()` with the finished array or list — or `setResult()` with the one model when the response carried a single value.
4. **Propagate a response-level error down into any result that has none.** A transport-level failure produces a response error and results with empty `error` slots; without this step, callers that check only the result see no error at all.

Step 4 must run **after** step 2, so it copies the typed Error model rather than the raw object or dictionary it came from.

If the response can't be imported at all, produce an `INVALID_RESPONSE` error (code 505) rather than returning a half-built model.

**Notes**:
- Handle an unrecognized component name gracefully — the factory returns null, which is not a crash
- `appState.setValueFromResult()` is what keeps local cached data synchronized with server responses; skipping it means medals, scoreboards and save slots silently never update

#### toObject() Override

Response *does* override one serialization method, and it is `toObject()`, not `prepareForJson()`.

**Purpose**: Emit the `result` property in the correct shape, since it may hold either a single result or an array or list of them.

**Behavior**:
- Get the base object from the parent's `toObject()`
- If `resultIsList()` is true, set `result` to the serialized `resultList`
- Else if `result` is not null, set `result` to the serialized `result`
- Return the object

**Why `toObject()` and not `prepareForJson()`:** `prepareForJson()` is defined as `toObject(true, true)`. Overriding the outer one leaves the inner one wrong, so anything calling `toObject()` directly — including a parent model serializing this one as a nested value — gets the unfixed shape. Override the method that does the work.

This is format selection, not serialization logic, which is why it stays on the model.

---

## Where serialization lives

Models are declarative: properties, identity members, validation. **They do not build requests, encrypt, or parse responses.** That work lives in two dedicated helpers alongside `Core`:

| Job | Where it lives |
|---|---|
| Building the gateway request object | [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) |
| Serializing an Execute, including encryption | [HttpRequestHelper](NewgroundsIO.HttpRequestHelper.md) |
| Parsing a raw response into typed results | [HttpResponseHelper](NewgroundsIO.HttpResponseHelper.md) |
| Selecting the output shape for a mixed-type property | the model (`Response.toObject()`) |

So `Execute`, `Request` and `Response` have **no** `prepareForJson()` or `importFromObject()` overrides. They carry only genuine model methods — `setComponent`, `setExecute`/`getExecute`/`executeIsList`, `setResult`/`getResult`/`resultIsList`. Each helper's page gives the full behavioral spec — its method signatures, the payload inclusion table, the load-bearing four-step response order, and the port-by-port variations.

**Why:** request building needs the encryption key, the app id, the debug flag and the session id — all of which live on `Core`. Reaching them from inside a model means every model has to know about `Core`'s internals, and the encryption timing problem described under `setComponent()` becomes much easier to get wrong. Keeping the wire format in one place also means there is one file to look at when the gateway protocol changes, rather than three models to keep agreeing with each other.

If your platform makes a different structure clearly better, that is a defensible deviation — but make it deliberately, and keep all of it in one place either way.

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
**Purpose**: Holds a session ID that arrived from outside the app — a URL query parameter, launch argument or FlashVar — rather than from a session this app started.  
**Default Value**: `""` (empty string, not null — `isPreauthenticated()` reads its length)

**When to set**:
- Set when a session ID is found in the launch environment, **alongside** setting `id` to the same value. Both are set; they are not alternatives.
- Reset to `""` when `clearSessionData()` is called

**Why it exists:** when a game is embedded on Newgrounds, the page hands it a session for an already-signed-in player. That session should not prompt for login, and it should not be discarded on sign-out the way an app-created session is. Keeping the original id in a second property is what makes that distinguishable later — `id` changes over a session's life, so comparing against it would not work.

Make both properties **public**. Session state is read and written from outside the model: [AppState](NewgroundsIO.AppState.md) sets `verified` from a successful `App.checkSession` / `App.startSession` result, and reads both when deciding session status.

#### isPreauthenticated()

**Purpose**: Reports whether this session came from the launch environment rather than being started by the app.

**Returns**: Boolean

**Behavior**:
- Return true if `preauthenticatedId` is non-empty **and** equals the current `id`
- Otherwise return false

Comparing the two matters: once the app starts its own session, `id` changes and this correctly stops reporting true, even though `preauthenticatedId` still holds the original value.

This is used to decide whether to show a login prompt at all — a preauthenticated session belongs to a player who is already signed in.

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

**Notes**: This method is called by **[AppState](NewgroundsIO.AppState.md)**`.getSessionStatus()` when a session expires or is cancelled, and by **[AppState](NewgroundsIO.AppState.md)**`.clearSession()` when logging out. It does NOT delete the session - it just clears the user authentication data while keeping the session structure intact.

---

### How the object-model wrapper methods call the API

All of the wrapper methods below (`Medal.unlock()`, `SaveSlot.clear()`, `SaveSlot.setData()`,
`ScoreBoard.getScores()`, `ScoreBoard.postScore()`) share one shape. Rather than building a
component model directly, they go through
**[core](NewgroundsIO.Core.md)**`.callComponent(componentPath, componentParams, handler, thisArg, callbackParams)`:

```
methodName(callback, thisArg):
    callbackParams = { callback: callback, thisArg: thisArg }
    if core is set:
        core.callComponent("Scope.method", { ...properties... }, this.onSomething, this, callbackParams)
```

Both `componentParams` (the `{ ...properties... }` argument) and `callbackParams` are ordinary
objects or dictionaries that you create empty and then populate — there is no special type
involved. `componentParams` carries the values the component needs (an `id`, a `data` string, and
so on); `callbackParams` is just a two-key container holding the developer's `callback` and their
`thisArg` so the private handler can find them again after the response comes back. Where the steps
below say "box ... into a `callbackParams` object," they mean exactly `{ callback: callback,
thisArg: thisArg }`.

Three reasons this matters, and why `executeComponent(component, callback)` cannot be
substituted:

1. **The object models must not import component classes.** Taking the path as a string is what
   keeps `Medal` from depending on `models.components.Medal.unlock`, which would otherwise make
   the model layer circular.
2. **The handler needs its own scope.** These methods hand `callComponent` a *private method of
   the model* (`this.onUnlock`), which has to run with the model as its scope so it can update
   `unlocked`, `medal_score`, and so on. That is what `thisArg` provides.
3. **The developer's callback has to survive the round trip.** It is boxed into
   `callbackParams` and handed back to the private handler, which unboxes it and invokes it
   once the model has been updated.

A two-argument `executeComponent(component, callback)` has nowhere to put either the scope or
the developer's callback, so the model could not update itself before notifying the caller.

> **The handler receives a `Response`, not a result.** Its signature is
> `handler(response, callbackParams)`. Get the result via `response.getResult()`.

---

### Every write method refuses foreign objects

Models returned by a cross-app read carry `foreignAppId` (see
**[BaseObject](NewgroundsIO.BaseObject)**). Cross-app access is **read-only** — no component
that writes accepts an `app_id` — so every write method starts by calling
`assertNotForeign(action, consequence)`, which throws when the object came from another app.

| Method | Guarded | Why |
|---|---|---|
| `Medal.unlock` | **Yes** | Would send a foreign medal id against this app → error 202 |
| `ScoreBoard.postScore` | **Yes** | Would send a foreign board id against this app → error 203 |
| `SaveSlot.saveData` | **Yes** | See below — this one succeeds |
| `SaveSlot.saveDataRaw` | **Yes** | Same, at the level below `saveData` |
| `SaveSlot.clearData` | **Yes** | Same, destructively |
| `SaveSlot.loadDataRaw` | No | Reads an absolute URL; needs no app context |
| `ScoreBoard.getScores` | No | Forwards `app_id` instead — see below |

Guard at the **top** of each method, before any work and before anything is sent, so the
mistake surfaces at the call site. `saveData` is guarded as well as `saveDataRaw` so the error
names the method the caller actually used, and so a large object is not encoded before failing.

> **The `SaveSlot` guards are not optional.** Medal and scoreboard ids are globally unique, so
> an unguarded write there is merely *rejected* — confusing, but harmless. `SaveSlot.id` is a
> per-app **slot number**, and every app has a slot 1. An unguarded write through a foreign slot
> therefore **succeeds**, silently overwriting the player's own save. A port that skips this
> check has a data-loss bug, not a missing nicety.

**`ScoreBoard.getScores` forwards rather than refuses.** A board loaded from another app keeps
reading from that app, so when `isForeign()` is true, set `componentParams.app_id` to
`foreignAppId`. Without it the gateway looks the board id up against *this* app and rejects it.

Every other filter still applies unchanged, **including `social`** — do not gate that on
`isForeign()`. The friends list is a site-wide relation rather than a per-app one, so "me and my
friends" means the same thing on another app's board, and a social leaderboard shared across a
series of games is one of the main things cross-app reads are for.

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
- **Description**: This medal, with `unlocked` updated to reflect the server's answer. Always the same instance the method was called on — never null, including on failure.
- **Type**: `NewgroundsIO.models.objects.Medal`
- **Required**

`error`
- **Description**: Error object if the unlock failed, null if successful. **This is the only reliable success signal** — `medal` is non-null either way.
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core.md)**`.callComponent("Medal.unlock", {id: this.id}, this.onUnlock, this, callbackParams)`
- In the private `onUnlock(response, callbackParams)` handler:
  - Determine whether the unlock actually succeeded — see **Detecting a failed unlock** below
  - Set this medal's `unlocked` to true **only if there was no error**
  - Invoke the developer's callback as `callback(medal, error)`, where `error` is null on success

#### Detecting a failed unlock:

A rejected unlock can surface at **either of two levels**, and both must be checked:

1. **The request failed** — no response, or the response's `success` is not true. Network
   failure, a gateway error, a malformed reply.
2. **The request succeeded but the component did not** — the response's `success` is true while
   the *result's* `success` is false. Unknown medal ID, no session, medal not owned by this app.

Checking only the first is the easy mistake, and it is why this needs stating: the gateway
returns HTTP success for a component that failed, so a library that trusts the outer flag alone
reports every rejected unlock as a success.

Resolve both into a single `error` value — the result's error if it has one, the response's
error otherwise, and a freshly created error if neither carries detail.

> ### ⚠️ Do not mark the medal unlocked unless the server accepted it
>
> It is tempting to set `unlocked = true` as soon as a response arrives. That leaves the medal
> permanently displaying as earned after a failure, and the local flag never self-corrects —
> a rejected unlock returns no medal object, so nothing later overwrites it.
>
> The same reasoning applies to anything downstream. A medal-popup component driven by this
> callback must not announce an unlock it did not get; guard on `error` before queueing the
> notification.

> **Why `error` and not the new point total.** Every wrapper callback in the library is
> `(value, error)`, and this method is the one that used to break the pattern by passing
> `medal_score` as its second argument. The point total is not lost: AppState updates it from
> the very same result, so it is available from `NGIO.getMedalScore()` as soon as the callback
> fires. A score cannot be reported and an error cannot be, so the error wins the slot.

> **Resolved:** do not short-circuit when `unlocked` is already true. Always call the server and
> preserve a stable callback contract of `(medal, error)`, with the same medal instance in the
> first slot on both success and failure.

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

#### clear(callback, thisArg)
**Purpose**: Clears all data from this save slot.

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
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core.md)**`.callComponent("CloudSave.clearSlot", {id: this.id}, handler, this, callbackParams)`
- In the handler, update this slot from `response.getResult()`, then invoke the developer's callback

**Debug mode**: `CloudSave.clearSlot` never deletes in debug mode. The returned slot describes the
slot **as it actually stands on the server** — still holding its existing file, size, datetime
and url if it had one, not the empty shape a real clear would have produced.

---

#### loadRaw(callback, thisArg)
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

#### load(callback, thisArg)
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
- Call `loadRaw()` with internal callback
- On success:
  - Try to decode raw data (JSON.parse or platform equivalent)
  - Call callback with (decodedData, null)
- On failure:
  - Call callback with (null, error)

---

#### setDataRaw(data, callback, thisArg)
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
- **Type**: `NewgroundsIO.models.results.CloudSave.setDataResult` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core.md)**`.callComponent("CloudSave.setData", {id: this.id, data: data}, handler, this, callbackParams)`
- In the handler, update this slot from `response.getResult()`, then invoke the developer's callback

**Debug mode**: `CloudSave.setData` validates the payload but never writes it. The returned slot
describes the slot **as it actually stands on the server** — the real size/datetime/url of an
earlier save if one exists there, or the empty shape if the slot has never been saved to. It does
**not** describe the data you just sent, so don't expect the returned size to match `data`'s
length. (See `clear()` below for the same rule applied to `CloudSave.clearSlot`, and
`postScore()` under ScoreBoard for a component with the opposite debug contract.)

---

#### setData(dataObject, callback, thisArg)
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

> The callback receives the **scores**, not the raw result wrapper — callers want
> the list. It is still `(value, error)` like every other wrapper callback, and
> `error` is the success signal. Resolve it from both levels before calling back:
> the request can fail, or it can succeed while the component result reports
> failure. When it failed, pass `null` for `scores` rather than reaching into a
> result that isn't there.

**The filters**

`filters` is a loose bag of options, not a model, and the mapping from it to component parameters is not one-to-one. Each entry below is a real rule, and skipping any of them produces subtly wrong scoreboard behavior.

| Filter key | Type | Default | Rule |
|---|---|---|---|
| `period` | String | `'D'` | Passed through. `'D'` is daily — apply the default rather than omitting the parameter |
| `limit` | Number | `10` | **Throws** if below 1 or above 100. The server clamps to that range; the library fails loudly instead — see below |
| `skip` | Number | `0` | Passed through, for pagination. Not bounded — see below |
| `social` | Boolean | *(omitted)* | Only applied when true **and** `core.hasSession()` is true. Silently dropped otherwise |
| `tag` | String | *(omitted)* | Passed through when non-null, **byte-for-byte** — see [Tags are lookup keys](#tags-are-lookup-keys) |
| `user_id` | Number | *(omitted)* | Sent as `user`. Throws if not a number |
| `user_name` | String | *(omitted)* | Sent as `user`. Throws if not a string |
| `user` | User model or object with `id` | *(omitted)* | Sends its `id` as `user`. Throws otherwise |

**The three user filters collapse onto one parameter.** `user_id`, `user_name` and `user` are three input forms for the same thing — the component takes a single `user` value. Check them in exactly that order and stop at the first one present; do not merge them or let a later one overwrite an earlier one.

**Why `social` is conditional:** a friends-only board is meaningless without knowing who "you" are, and sending it unauthenticated is a request the server can't answer. Dropping it quietly is deliberate — it degrades to the global board rather than failing.

**Why `limit` throws instead of clamping:** a board can hold far more than 100 scores, so an unchecked request for 500 comes back short with no indication that the rest were never considered — which looks exactly like a board that only has 100 entries. Throwing at the call site turns a wrong result into an immediate, obvious error.

> **Measured, not assumed.** Against a board holding more than 100 scores — a smaller board can't show this, since "at most 100" is satisfied trivially either way — `limit: 500` returns exactly 100 rows and reports `limit: 100`; `limit: 0` reports `limit: 1`.

> **Match the server's bounds, not its behavior.** Use the same 1–100 range the gateway clamps to, but fail instead of clamping. The values agree; the reaction deliberately does not.

**`skip` is not bounded and pagination is not capped.** Boards can hold an unbounded number of rows, so `skip: 500` is a legitimate request that returns real scores. Pass `skip` through untouched — the 1–100 rule applies to page *size* only, never to how far into the list you can page.

**Behavior**:
- Start `componentParams` empty
- Apply the filter rules above, in the order listed, to fill it
- Add this scoreboard's `id` to `componentParams`
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core.md)**`.callComponent("ScoreBoard.getScores", componentParams, this.onScoresLoaded, this, callbackParams)`
- In `onScoresLoaded(response, callbackParams)`, read the scores from `response.getResult()`, then invoke the developer's callback as `callback(scores, error)`

Note that the component instance is built by `callComponent` from the name — you do not construct one here.

---

#### postScore(value, tag, callback, thisArg)
**Purpose**: Posts a new score to this scoreboard.

**Parameters**:
`value`
- **Description**: The numeric score value to post
- **Type**: Number
- **Required**
- **The server stores a 32-bit integer** — see [Score values are reshaped, not rejected](#score-values-are-reshaped-not-rejected) below

`tag`
- **Description**: Optional tag for categorizing the score
- **Type**: String
- **Optional**
- **Pass it through byte-for-byte** — see [Tags are lookup keys](#tags-are-lookup-keys) below

`callback`
- **Signature**: `callback(result, error)`
- **Type**: Function
- **Optional**

**Returns**: Nothing (or Promise if using Promise pattern)

**Debug mode**: nothing is written — no score is earned, no personal best archived, the board
isn't flagged as used — but the returned `Score` carries the **hypothetical** value the post
*would* have scored (on an incremental board, the running total the player would have ended up
with), not the board's actual current state. This is the opposite of `CloudSave`'s debug
contract above (`setData`/`clear()`), which mirrors real current state rather than a
hypothetical result — don't assume the two components behave the same way under debug mode.

---

#### Score values are reshaped, not rejected

The gateway stores a **32-bit integer**. Anything else is adjusted **silently**, and the post still
succeeds:

| You post | The server stores |
|---|---|
| `1.9` | `1` — truncated **toward zero**, not rounded and not floored |
| `-1.9` | `-1` — same rule, so it rounds *up* for negatives |
| `5000000000` | `2147483647` — clamped to the ceiling |
| `-5000000000` | `-2147483648` — clamped to the floor |

Nothing surfaces as an error, and the result carries the adjusted value. A game scoring in
milliseconds, or accumulating a running total across sessions, can cross that ceiling and then find
**every subsequent score identical** — the scoreboard stops moving and nothing explains why.

**For port authors — do not round or range-check on the caller's behalf.**

> Document it; do not enforce it. This is the same reasoning as the tag rule above: the server is
> the authority on what it stores, and a port that invents its own limits disagrees with every
> other port *and* with scores those games have already posted. Pass the developer's value through.
>
> If your language has an integer type, taking this parameter as a float anyway is the honest
> signature. The truncation belongs to the server, and a local cast moves the surprise earlier
> without removing it.
>
> Read `value` back off the result when the exact stored number matters — that is the only
> authoritative answer.

**For game developers — round and range-check before posting.**

> `Math.round()` (or your platform's equivalent) if fractional scores are possible, and a ceiling
> check if the score can grow without bound. Scaling a large score down — centiseconds instead of
> milliseconds, or thousands instead of units — is usually better than clamping at the top.
>
> `Score.value` has the same range on the way back, and `formatted_value` carries the display form
> configured in your scoreboard settings.

---

#### Tags are lookup keys

A tag is not a display string. Its entire purpose is to be **matched** — you attach one with
`postScore` and later hand the same string to `getScores` to filter on it. The API description
says as much: *"An optional tag that can be used to filter scores via ScoreBoard.getScores."*

That makes it a key, and keys have requirements that display text does not.

**For port authors — pass it through untouched.**

> Do **not** validate, reject, normalize, case-fold, trim or transform the tag. Send exactly the
> string the developer gave you. Games published over many years already use whatever they use,
> and a library that "helpfully" cleans up a tag would stop those games from matching their own
> existing scores. There is no enforcement anywhere in the stack, and adding some in one port
> would make that port silently incompatible with every other one.
>
> The only tag handling your library should do is *"omit the parameter if the string is
> empty."* That is the complete rule.

**For game developers — keep tags in ASCII.**

The recommended shape is a slug: `[A-Za-z0-9_.:-]`, e.g. `level-3`, `hard`, `speedrun_any`.
Nothing stops you using more than that, but matching stops being dependable outside it, and both
of the ways it breaks are silent — you get an empty result set rather than an error.

**Two things go wrong outside ASCII.**

*Normalization.* `é` can be the single code point U+00E9, or `e` followed by the combining accent
U+0301. The two look identical in every editor and are different strings. Tag a score from one
toolchain, filter for it from another, and it will simply never match. Nothing in the stack
normalizes on your behalf, so both forms coexist as distinct keys.

*Collation.* Matching is case-insensitive, and which characters count as "equal" beyond that is
decided by the collation of the column being compared — and different collations genuinely
disagree about non-ASCII. Within `[A-Za-z0-9]` every collation in common use agrees exactly, so
an ASCII tag means the same thing everywhere. Outside it, equality becomes a property of the
storage rather than of your string.

Note the case-insensitivity regardless of charset: **`Hard` and `hard` are the same tag.** Do not
rely on case to distinguish two tags.

**Callback Parameters**:
`result`
- **Description**: The ScoreBoard.postScore result object
- **Type**: `NewgroundsIO.models.results.ScoreBoard.postScoreResult` or null
- **Required**

`error`
- **Description**: Error object if failed, null if successful
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Required**

**Behavior**:
- Create an empty `componentParams` object or dictionary, then add this scoreboard's `id` and the provided `value` to it
- If tag provided: add `tag` to `componentParams`
- Box the caller's `callback` and `thisArg` into a `callbackParams` object
- If `core` is set, call **[core](NewgroundsIO.Core.md)**`.callComponent("ScoreBoard.postScore", componentParams, this.onPostScore, this, callbackParams)`
- In `onPostScore(response, callbackParams)`, read the posted score from `response.getResult()`, then invoke the developer's callback
