# BaseObject

## Namespace:
`NewgroundsIO`

> Note that this is **not** `NewgroundsIO.models`. Keep `models` for generated output only. A
> model generator owns that directory outright and rebuilds the whole thing, which is only safe
> as long as nothing hand-written is living in there. Base classes are hand-written, so they sit
> one level up, alongside `Core`, `AppState`, and `Errors`.

## Overview

The **BaseObject** class is the parent class for all model objects in the Newgrounds.io library. It serves as the main point for:
- **Serializing to/from JSON**: Converting between model instances and JSON-compatible objects
- **Validating required properties**: Ensuring models have all necessary data before use
- **Strict typing for ambiguous models**: Providing type safety when working with dynamic or loosely-typed data

All object, component, and result models extend this class to inherit shared functionality for property management, validation, and JSON serialization.

See the [Model Generation](Model-Generation) guide for more information about creating specific object models.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **Universal Base** - Provides common functionality needed by all model classes
- **Type Safety** - Enables property type casting and validation
- **Serialization** - Handles conversion to/from JSON format using platform-specific JSON encoding methods
- **Extensibility** - Designed to be extended by **BaseComponent** and **BaseResult** classes
- **Core Integration** - Assumes `NewgroundsIO.Core` is properly documented and available for advanced features

---

## Where it sits

`BaseObject` is the root that every model extends: directly, for objects like `User` and `Medal`,
and by way of [BaseComponent](NewgroundsIO.BaseComponent) or
[BaseResult](NewgroundsIO.BaseResult) for everything else. It supplies import, type-casting, and
validation. The casting machinery calls the
[object factory](Model-Generation#object-factory-pattern) to build nested models, and validation
raises [Errors](NewgroundsIO.Errors) codes.

Build order: step 2. See [Home: Recommended Build Order](Home#recommended-build-order). It
depends only on `Errors`. The factory it casts through doesn't exist until step 4, but as with
`Errors`, you write the class first and those call sites resolve once the generator has run.

---

## Abstract Properties
These properties should be defined by classes that extend BaseObject.

### objectName
- **Type**: String
- **Description**: The identifier name of the object (e.g., "User", "Medal.unlock", "Session")
- **Required**
- **Notes**: Must be unique per model class within the same `objectType`. Used with `objectType` for type verification when importing between models.

### objectType
- **Type**: String
- **Description**: The category of model this represents. Valid values are:
  - "object" - For data models like User, Medal, Session, etc.
  - "component" - For API component models like Medal.unlock, App.checkSession, etc.
  - "result" - For component result wrappers
- **Required**
- **Notes**: Used with `objectName` to create a unique identifier via `getFullObjectName()`.

### propertyNames
- **Type**: Array or List of Strings
- **Description**: An array or list of property names this model should have. Used to iterate objects when importing data.
- **Notes**: Some languages can extract these from class definitions automatically. You may be able to do that instead of maintaining this by hand.

### requiredProperties
- **Type**: Array or List of Strings
- **Description**: An array or list of property names that must be set for the object to be valid
- **Default Value**: Empty array or list

### castTypes
- **Type**: Object or Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Used by `castToExpectedType()` to ensure proper type conversion. Some languages can derive types from class definitions, prototypes, or reflection. You may be able to use those features instead of manually defining this map.

### core
- **Type**: `NewgroundsIO.Core`
- **Description**: Reference to the core object instance
- **Default Value**: null
- **Notes**: Provides access to app ID and app state values, along with encoding, encryption and networking methods.

---

## Instance Properties

Unlike the abstract properties above, these are declared once on BaseObject itself and are not overridden by subclasses.

### error
- **Type**: Error model, or null
- **Description**: Error details, if something went wrong. Can be set on any model.
- **Default Value**: null
- **Notes**: Populated by a dedicated branch in `importFromObject()`, **not** through `castTypes`, because it exists on every model rather than being declared per-model.

### foreignAppId
- **Type**: String, or null
- **Description**: The App ID this object's data was loaded from, when it came from a **different** app than the one this client is running as. Null for ordinary local data, which is the overwhelmingly common case.
- **Default Value**: null
- **Notes**: Set by NGIO's `loadExternal*` methods, on the returned model and everything nested inside it.

  It exists because a model returned by a cross-app read would otherwise look identical to a local one, while behaving very differently. Cross-app access is **read-only**. No component that writes accepts an `app_id`, so calling one on a foreign object sends that object's id against *your* app.

  Read it through `isForeign()` rather than testing it directly, and see `assertNotForeign()` for how the write methods enforce it.

### parent
- **Type**: `BaseObject`, or null
- **Description**: The model this one is nested inside, if any
- **Default Value**: null
- **Notes**: Used by `getObjectPath()`, and **only** by it. Assigned by `importFromObject()` when this object gets built as another model's property. Nothing in the request or response path reads it, which makes it safe for debugging and unsafe to build behavior on.

### parentPropertyName
- **Type**: String, or null
- **Description**: The property name this model occupies on its `parent`, with an index for array or list members (`"scores[3]"`)
- **Default Value**: null
- **Notes**: Both this and `parent` have to be set for `getObjectPath()` to walk upward. Include the index for array or list members. *"A Score failed to import"* is not much of an answer when a scoreboard just returned a hundred of them.

### objectId
- **Type**: Number
- **Description**: A unique id assigned at construction, from a class-level counter
- **Default Value**: -1 until the constructor runs
- **Notes**: **Debugging only.** It's useful for confirming whether you're looking at the same instance or at a replacement, which comes up when you're reasoning about the reference-stability contract described under `importFromObject`. Never send it to the server, and never rely on it for identity in application logic. It's per-run, and it means nothing across sessions.

---

## toString()

**Asynchronous**: No

### Purpose:
A human-readable string for logging, debugging and display.

### Parameters:
None.

### Returns:
A string. The base implementation returns `objectName`, so a `Medal` renders as `"Medal"`.

### Notes:
- **Models are expected to override this.** The base return is a fallback, not the intended output. A `Medal` is far more useful as `"Medal #5 - Hard Boiled"` than as just `"Medal"`. The generator's per-model partials override it for exactly that reason, so leaving it off the base class breaks every one of those overrides.
- Implement it as whatever your language uses for automatic string conversion: `toString`, `__str__`, `Display` or `ToString`, and so on. That way interpolation and log statements pick it up without the caller having to ask.

---

## Public API
These are methods other scripts can access.

### isForeign()

#### Purpose:
Returns true if this object's data was loaded from another app.

#### Parameters:
None.

#### Returns:
Boolean. True when `foreignAppId` is set to a non-empty string.

#### Notes:
Prefer this over testing `foreignAppId` directly. It treats an empty string the same as null, so a stamp that never took can't read as a foreign object. If it could, ordinary **local** writes would start getting blocked, which breaks the game.

---

### assertNotForeign(`action`, `consequence`)

#### Purpose:
Refuses a write on an object that was loaded from another app. Call it at the top of every write method, before any work happens and before anything is sent, so that a mistake surfaces at the call site instead of turning up later as a puzzling gateway error.

#### Parameters:
`action`
- **Description**: Name of the refused method, e.g. `"unlock()"`
- **Type**: String
- **Required**

`consequence`
- **Description**: One sentence describing what would have happened
- **Type**: String
- **Required**

#### Returns:
Nothing. Throws if `isForeign()` is true.

#### Notes:
**Call it from**: `Medal.unlock`, `ScoreBoard.postScore`, `SaveSlot.saveData`, `SaveSlot.saveDataRaw`, `SaveSlot.clearData`.

**Do not call it from reads.** `SaveSlot.loadDataRaw` fetches the absolute URL the server returned with the slot, so it needs no app context and works cross-app as-is. `ScoreBoard.getScores` forwards the `app_id` instead. See [Model Generation](Model-Generation).

> **Throw, don't report through the callback.** Calling a write on a foreign object is a programming error, not a runtime condition the caller can do anything about. Every write method takes an **optional** callback, so an error delivered that way gets silently discarded by exactly the callers most likely to make the mistake in the first place.

> **This matters most for CloudSave.** Medal and scoreboard ids are globally unique, so a misdirected write to one just gets rejected by the gateway: confusing, but harmless. `SaveSlot.id` is a per-app **slot number**, and every app has a slot 1. So writing through a foreign slot **succeeds**, and quietly overwrites the player's own save data. This check is the only thing standing between a cross-app read and real data loss. Don't write it off as a nicety.

The thrown message should name the object, the app it came from, the method being refused, and the consequence. Your users are going to read that message, not your source:

```
SaveSlot #1 was loaded from app 39685:NJ1KkPGb, not this one, and saveData() writes
through this app's session. Slot numbers are per-app, so this would overwrite THIS
app's slot 1 instead. Cross-app access is read-only - see the NGIO.loadExternal* methods.
```

---

### importFromObject(`importObject`)

#### Purpose:
Imports property values from another object into this model, with automatic type casting for all values. Accepts either a simple object or dictionary (such as decoded JSON) or an instance of the same model class.

#### Parameters:
`importObject`
- **Type**: Object or Dictionary, or an instance of the same model class
- **Description**: The source object to import properties from
- **Required**

#### Returns:
Nothing.

#### Notes:
- **This is a full replace, not a patch.** Any property the import leaves out gets reset to its default, rather than keeping whatever value it was holding. See [Why absent properties reset](#why-absent-properties-reset) for the reasoning, and [Filling absent properties](#filling-absent-properties-the-default-instance) for what "default" means when it can't be determined.
- A null or undefined `importObject` is **not** an error. Return silently. Model factories routinely construct empty instances by importing null, so throwing here breaks the common path.
- This method should throw an error if `importObject` is a non-null value that is not a simple object or dictionary and not an instance of the same model class.
- In strict typed languages, you may need to check the type of `importObject` using reflection, type checking, or instanceof operators.
- All values are cast through `castToExpectedType()` to ensure type safety, even when copying from another model instance.
- When importing from a BaseObject instance, verify it's the same type, using `getFullObjectName()` or an equivalent same-class check. You can't import a component.Medal.unlock into an object.Medal, for instance. This is a **type** comparison, not a positional one: a nested model and a standalone one of the same class have to compare equal, or importing a result's `session` into `appState.session` fails.
- Properties in `importObject` that are not in this model's `propertyNames` list are ignored.

#### Behavior:

- If `importObject` is null or undefined, return without doing anything.

- **Resolve the source into a plain object or dictionary.**
  - If `importObject` is a `BaseObject` instance:
    - Verify it's the same type as this object, by comparing `getFullObjectName()` results or with an equivalent same-class check where your language supports one reliably. If they differ, throw. For example: "Cannot import object.User into object.Medal", or "Cannot import component.Medal.unlock into result.Medal.unlock".
    - Call `importObject.toObject(false, false)`, meaning **not recursive, nulls included**, and use the returned object as the source for the steps below. Every declared property has to be present in it, or the absent-property handling below would wrongly reset properties on a model-to-model copy.
  - Otherwise, verify `importObject` is a plain object or dictionary, meaning a basic key/value structure. If it's neither that nor a `BaseObject` instance, throw.

- **Build the default instance** used to fill absent properties (see [Filling absent properties](#filling-absent-properties-the-default-instance) below). Objects and results get a throwaway instance of their own type, read at property-lookup time rather than hardcoded, so this stays correct as the schema changes. Components get `null` here, since they're handled by their own branch in the loop.

- **Iterate `propertyNames`.** For each property, test whether it's **present** in the source. Test for *missing* specifically, because an explicit `null` is a real value the server sent, and it has to be imported as `null` rather than treated as absent.

  - **If present:** read the value, pass it through `castToExpectedType(propertyName, value)`, and assign the result to this model.

    Then **record the child's position**. If the assigned value is a model, set its `parent` to this object and its `parentPropertyName` to this property name. If it's an array or list, do the same for each model inside it, with the index appended (`"scores[3]"`). Do this **here, not inside `castToExpectedType()`**, so that a subclass overriding the cast still gets the links, and so arrays and lists are handled in one place. This is what makes [getObjectPath()](#getobjectpath) work.

  - **If absent:**
    - If `objectType` is `"component"`: set the property to `null`, unconditionally, and don't consult the default instance at all (see [Components are the exception](#components-are-the-exception) below).
    - Otherwise, if the default instance was built, assign its value for this property.
    - Otherwise, leave the property at whatever the constructor set. **Do not index into the failed lookup.** On strict platforms that's a null-reference crash on every import that takes this path.

- **After the loop, handle `error` separately.** If the source contains a non-null `error`, build an `Error` model from it through the object factory, assign it, and record its position the same way. `error` is deliberately in neither `castTypes` nor `propertyNames`, since it's present on every model rather than declared per-model, so the loop never sees it. Without this step, a failed nested `Error` model would report no path at all.

#### Why it accepts a model instance

Importing from decoded JSON is the common case. Accepting an instance of the *same* model class is the deliberate one, because that's how a cached object gets refreshed **in place** instead of replaced.

[AppState](NewgroundsIO.AppState) holds long-lived instances that a game's UI binds to and observes: the cached medals, scoreboards, and save slots, plus the session. As results arrive, `setValueFromResult()` finds the cached instance whose `id` matches an incoming, already-typed one, and calls `cached.importFromObject(incoming)` rather than swapping `cached` out. The instance identity survives, so every reference and observer the game is holding stays live. Only the field values change.

That's the reason for the same-type branch, and for still routing every value through `castToExpectedType()` even when the source is already a model. [Object identity and reference stability](#object-identity-and-reference-stability) below covers which objects get this treatment and how the matching works, and [AppState: setValueFromResult](NewgroundsIO.AppState#setvaluefromresultresultobject) has the full mechanism.

Since this is one of the first classes you'll build, none of that payoff is visible yet. But designing `importFromObject()` to merge into an existing instance now is what lets the observer and cache layer get added later without coming back to revisit this.

#### Why absent properties reset

Server results are complete snapshots, not deltas. If an omitted property held onto its previous value, there'd be no way to express "this is no longer true". A medal that stopped being unlocked, because the session ended or a different user signed in, would keep reporting `unlocked = true` forever, since "not mentioned" and "no longer true" look identical on the wire.

Which leads to one rule worth stating plainly: **never use `importFromObject` to apply a partial update.** Anything you leave out gets erased.

#### Filling absent properties: the default instance

For an **object** or a **result**, an absent property gets set to that model's declared default. Those defaults are read off a throwaway instance built through the object factory, so this code carries no hardcoded values and follows the schema as it changes.

Building that instance isn't just `ObjectFactory.CreateObject(objectName, ...)`. That resolves fine for object models like `"Medal"` and `"Session"`, but a result's `objectName` is a dotted component path (`"Medal.unlock"`) that `CreateObject` has no case for. A naive lookup silently returns nothing, which drops every result property into the "leave the constructor value" branch. So dispatch on `objectType`:

- `objectType == "object"`: use `ObjectFactory.CreateObject(objectName, null, core)`
- `objectType == "result"`: split `objectName` on its first `.` into `scope` and `method`, then use `ObjectFactory.CreateResult(scope, method, null, core)`

If a result's `objectName` has no `.` to split on, return null and let the "leave the constructor value" fallback handle it like any other failed lookup. That shouldn't happen, but the factory can't split what isn't there.

Applying declared defaults to absent result properties is correct precisely because a result is a complete server snapshot (see [Why absent properties reset](#why-absent-properties-reset)). An absent property genuinely does mean "back to default".

#### Components are the exception

A component is **not** a snapshot. It gets built from a developer-supplied *partial* parameter set, usually through `ObjectFactory.CreateComponent(scope, method, props, core)`, where `props` holds only the things the caller actually set. An absent optional parameter has to stay absent, so that `toObject()`'s `excludeNulls` pass drops it from the wire. It must **not** come back as its type's zero value: `false` for a `Boolean`, `0` for a `Number`.

Neither strategy from the previous section gets you that:

- **Declared defaults** are wrong here for the mirror image of the reason they're right for results. There's no snapshot to restore. That's why `buildDefaultInstance()` returns null for components instead of dispatching to `CreateComponent`. A successful lookup there would just copy the fresh instance's field defaults onto every absent property.
- **Leaving the constructor value** lands on the same wrong value anyway, because a non-nullable primitive field's own initializer already *is* `false` or `0`.

So the loop gives components a **third branch**: when `objectType == "component"` and a property is absent, set it to `null` outright. This branch is unconditional and runs before the default instance would ever be consulted, so it completely replaces the object and result absent-handling for components. The default-instance lookup plays no part in a component's absent properties. This branch is what makes `ScoreBoard.getScores({ id: 6510 })`, with `social` never mentioned, drop `social` from the wire instead of sending `social: false`.

**Platform limit:** this is only fully effective where a strictly-typed primitive can hold `null` at runtime, which covers AS2, TypeScript, and JavaScript. In ActionScript 3, a `null` assigned to a `:Boolean`, `:int`, `:uint`, or `:Number` gets silently coerced back to `false`, `0`, `0`, or `NaN`, which makes the branch a harmless no-op for a strictly-typed AS3 primitive. In the current schema that's exactly two properties, `ScoreBoard.getScores.social` and `App.startSession.force`, and both are booleans. Getting a real wire-drop for those in AS3 would take a nullable or boxed property type, which is a bigger change than this covers. Implement the branch anyway. It stays structurally consistent with AS2 and TypeScript, and it's fully effective for `String`-typed and object-typed component properties.

---

### Object identity and reference stability

`importFromObject()` does not preserve object identity. Nested models are replaced, not updated in place. **There's no option to change that, and you shouldn't add one.** Preserving identity isn't implementable at this layer anyway: it would need the incoming value to carry a type field identifying itself, and server JSON doesn't carry one.

Here's the contract your library should actually provide:

> Object identity is preserved for AppState's cached collections and for the session. When a result arrives, matching entries get updated in place via `importFromObject()` rather than replaced, so references your UI is holding stay valid. Objects reached any other way may be replaced.

That belongs in AppState rather than here because preserving a collection means knowing that incoming medal #5 *is* existing medal #5. `BaseObject` has no concept of identity at all, while AppState matches on `id` and already handles this correctly. If you find you need broader reference stability later, the right shape for it is an event or observer mechanism, not a flag on import.

---

### getFullObjectName()

#### Purpose:
Returns a fully qualified name combining `objectType` and `objectName` for unique identification and validation purposes.

#### Parameters:
None.

#### Returns:
`fullObjectName`:
- **Description**: A string combining objectType and objectName (e.g., "object.User", "component.Medal.unlock", "result.Medal.unlock")
- **Type**: String
- **Required**

#### Notes:
- **This is a simple, portable way to test that two models are the same type.** It's what the `importFromObject` type check uses, and it's handy in logs and error messages. For a plain same-type test it isn't the only option: a language with dependable runtime type information can compare classes directly, with `instanceof`, `is`, `getClass()`, `getQualifiedClassName()`, and so on. That's equally correct, and often the more idiomatic choice. The model classes map one-to-one onto these names, so the two approaches agree. Pick whichever suits your platform. Even in a log line, the concrete class name may carry more detail than this string does.
- **Where the name earns its keep is across `objectType`.** `component.Medal.unlock` and `result.Medal.unlock` are separate, unrelated classes, but they share the `objectName` `"Medal.unlock"`. That's how [Core](NewgroundsIO.Core) pairs a component with the result that comes back for it, and how it builds a preflight failure's result from the component that got refused. A class comparison can't express that a result "belongs to" a component, but the `objectType` and `objectName` split can.
- Keep the format consistent across all implementations. "objectType.objectName" is the recommendation.
- **This is a type identity, not a location.** The same class reports the same name no matter where it sits. For where a model sits in a tree, see [getObjectPath()](#getobjectpath).

#### Behavior:
- Return `objectType`, a period ("."), and `objectName`

So a Medal reports `"object.Medal"` whether it's standalone or nested inside an unlock result, which is exactly what lets `importFromObject` use it as a type check.

> **Do not fold `parent` into this.** `getFullObjectName()` returns a model's **type**
> (`object.Medal`), not its **path** (`result.App.checkSession.session`). The type check in
> `importFromObject` has to compare types, never tree position.
>
> A positional comparison breaks session handling. Libraries import a nested `result.session`
> **into** the standalone `appState.session`, and comparing by position rejects that as a type
> mismatch.
>
> Keep the two ideas apart. Type identity answers *"may I import this?"*, and the path answers
> *"where did this come from?"*. One method each.

---

### getObjectPath()

**Asynchronous**: No

#### Purpose:
Reports where this object sits in the model tree. **For debugging only.**

#### Parameters:
None.

#### Returns:
`objectPath`:
- **Description**: The path from the root model down to this one
- **Type**: String
- **Required**

#### Notes:
- A standalone model returns its `getFullObjectName()`. A nested one returns its parent's path plus the property it occupies.
- **Never use this for type comparison.** That's `getFullObjectName()`'s job.
- *"A Score failed to import"* is not much of an answer when a scoreboard just returned a hundred of them. This tells you which one.

| Where the model came from | `getObjectPath()` |
|---|---|
| `new Medal()` | `object.Medal` |
| the `medal` on an unlock result | `result.Medal.unlock.medal` |
| the fourth entry of a `getScores` result | `result.ScoreBoard.getScores.scores[3]` |

#### Behavior:
- **Walk upward, don't recurse.** Nothing should ever build a cycle, but a debugging aid that crashes while you're debugging is worse than useless, and on some runtimes a runaway recursion halts the entire application rather than just this call. Cap the walk; 64 levels is plenty.
- Start with an empty array or list of segments, and a cursor pointed at this object
- While the cursor is not null:
  - If it has both a `parent` and a `parentPropertyName`, prepend `parentPropertyName` and move the cursor to `parent`
  - Otherwise prepend the cursor's `getFullObjectName()`, since it's the root, and stop
- Return the segments joined with periods

---

### castToExpectedType(`propertyName`, `value`)

#### Purpose:
Converts a property value to the correct type based on the model's `castTypes` definition.

#### Parameters:
`propertyName`
- **Type**: String
- **Description**: The name of the property being cast
- **Required**

`value`
- **Type**: Any/Mixed
- **Description**: The raw value to be cast
- **Required**

#### Returns:
The value cast to the appropriate type (native type, model instance, or array or list).

#### Notes:
- In strict typed languages, you may need to perform additional casting on the returned value when assigning it to strongly-typed properties.
- The return type may vary based on the cast type definition, so handle accordingly.

#### The `castTypes` value format

`castTypes` maps a property name to a **string**, and the strings are matched exactly. There are four forms:

| Form | Example | Meaning |
|---|---|---|
| A model name | `"Medal"` | Build one instance of that model |
| `array-of-` + a model name | `"array-of-Score"` | Build an array or list of that model |
| A primitive name | `"number"`, `"string"`, `"boolean"` | Coerce to that native type |
| `"Array"` | `"Array"` | Pass the array through **uncast** |

The array prefix is exactly `array-of-`. That's nine characters, stripped by position to get the item type. Don't substitute `Array<Medal>`, `Medal[]`, or any other spelling, because nothing parses those.

**`"Array"` is not a model name**, even though it looks like one. The generator emits it for a property declared as an array with no element type, and the current schema has two: `Execute.parameters` and `Result.data`. Both hold arbitrary component-shaped data with no model to cast to. The final branch below has to exclude it explicitly, or the factory gets asked for a model class called `"Array"` and the property comes back null.

In practice you'll mostly emit the first two forms. JSON already delivers primitives correctly typed, so declaring only the object and array casts is enough, and you can leave primitives out of the map entirely. Declare them if your language needs the explicit coercion.

#### Behavior:
- If `value` is null or undefined, return null

  This rule is unconditional. It runs before any castType lookup, for every property,
  primitives included, whether or not the property is required and whether or not it has a
  non-null default.

  **If you're porting to a statically-typed language, that means a generated property's type
  has to allow null unless the schema marks the property required.** Declaring a bare
  `number` or `boolean` is a promise the code can't keep, because `importFromObject()` can
  still assign a real `null` through this path regardless of what the constructor put there
  to begin with. These are two separate questions: what a freshly-constructed instance holds
  is its default literal, and what its declared type has to allow is null, any time the
  schema doesn't require the property.

- Look up `propertyName` in the `castTypes` object
- If no cast type is defined:
  - Return `value` as-is

- If cast type is `"string"`:
  - Convert to string and return

- If cast type is `"number"`:
  - Convert to your language's **widest** numeric type and return. Don't truncate to an integer here.
  - To be precise about why: every numeric property in the current schema is declared `int`, with no `float` anywhere in it, `Score.value`, `Medal.value`, and `SaveSlot.timestamp` included. So truncating wouldn't corrupt anything *today*. The cast path stays wide because `"number"` is a single cast type standing in for whatever the schema happens to declare. Widening costs you nothing, while narrowing silently loses data the day a float shows up.
  - **This is about the cast, not about your model property types.** Generate those from the schema's own `int` and `float` distinction, so `Medal.id` stays an integer in your public API instead of becoming a float on the strength of this rule.

- If cast type is `"boolean"`:
  - If the value is a string, return whether it equals `"true"` (case-insensitive)
  - Otherwise convert to boolean and return

- If cast type starts with `"array-of-"`:
  - Take the item type name from the rest of the string
  - Create an empty array or list
  - If `value` is an array or list: for each element, build an instance of the item type from it via the object factory and append. Non-object elements are appended unchanged.
  - Else if `value` is a single object: build one instance and return a one-element array or list. When a collection has exactly one member, the gateway sends a bare object instead of an array or list, so this is a normal case rather than a defensive one.
  - Else: return an empty array or list

- If cast type is `"Array"`:
  - Return `value` unchanged. This is the uncast pass-through described above, and it has to be tested **before** the model-name branch below, or the factory ends up being asked for a class named `"Array"`.

- Otherwise the cast type names a model:
  - If `value` is an object (and not an array or list), build an instance of that model from it via the object factory and return it
  - Otherwise return `value` unchanged

#### Always build nested models through the object factory

Every model-building step above goes through the factory, and passes this model's `core` reference along with the data. Both parts matter:

- **The factory** is the only thing that maps a type *name* to a class. The name arrives here as a runtime string, so there's nothing else to resolve it with. The factory is also where name collisions get handled: a schema type called `Error` gets emitted under a different class name in most languages, but it's still looked up as `"Error"`.
- **`core` has to be attached before the nested object imports its own data**, or the level below it can't build *its* nested objects. That's why the factory constructs, assigns `core`, and imports, in that order, rather than passing data to a constructor.

---

### hasValidProperties()

#### Purpose:
Checks whether all required properties have been set with valid values.

#### Parameters:
None.

#### Returns:
`isValid`:
- **Description**: True if all required properties are set with valid values, false otherwise
- **Type**: Boolean
- **Required**

#### Notes:
- The `BaseComponent` class extends this validation with a session check.

#### Behavior:
- Return true if [getPreflightError()](#getpreflighterror) returns null, false otherwise

**Derive one from the other rather than writing the rules out twice.** Two implementations of the
same check will drift apart eventually, and the one that drifts is always the one nothing calls.

---

### getPreflightError()

**Asynchronous**: No

#### Purpose:
Returns *why* this object would be rejected, or null if it's valid.

#### Parameters:
None.

#### Returns:
`error`:
- **Description**: An error describing the first problem found, or null if the object is valid
- **Type**: `NewgroundsIO.models.objects.Error` or null

#### Notes:
- **`Core` calls this before sending**, so a component that has no chance of succeeding gets refused without spending a network round trip. See [Core](NewgroundsIO.Core) and [BaseComponent](NewgroundsIO.BaseComponent).
- A boolean isn't enough for that job. When the refusal arrives *instead of* a server response, the caller needs what the server would have given it: a real error object with a code it can branch on.
- **What it returns is an instance of the generated `Error` model**, the same class results carry in their `error` property. Not a string, and not a language-native exception. Most languages reserve `Error`, so that class usually gets generated under another name like `NgioError`, and if you built your models first you already know what yours is called. Build it through [Errors.getError()](NewgroundsIO.Errors#geterrorerrorcode-errormessage-appendmessage) rather than constructing it directly, since that routes through the object factory, which owns the schema-name-to-class mapping.
- **Use the code the gateway would have used**, which is `MISSING_PARAMETER` (102) for an absent required property. A locally-refused call should be indistinguishable from a server-refused one apart from how fast it comes back.
- This is not the same as [getValidationErrors()](#getvalidationerrors), despite how close the names are. That one lists *every* missing property as a plain string, for a developer reading a report. This one returns the *first* problem as a real error model, for a caller reading a refusal. If the two names are too similar in your language, rename this one, but keep both behaviors.

#### Behavior:
- Iterate through each property name in `requiredProperties`
- For each required property:
  - Check if the property exists and is not null/undefined
  - For string properties, also check that the string is not empty (length > 0)
  - For array or list properties, also check that it is not empty (length > 0)
  - Note: The number 0 and boolean false are considered valid values
  - If any required property is missing or invalid:
    - Return a `MISSING_PARAMETER` error, meaning an `Error` model built via `Errors.getError(Errors.MISSING_PARAMETER, ...)`, whose message **names this object and the property**. "Missing a required parameter" on its own sends a developer off to re-read their whole call site, instead of the one line that's actually wrong.
- If all required properties are valid:
  - Return null

---

### getValidationErrors()

#### Purpose:
Returns an array or list of validation errors for missing or invalid required properties.

#### Parameters:
None.

#### Returns:
`errors`:
- **Description**: An array or list of error messages describing missing or invalid properties, or an empty array or list if all required properties are valid
- **Type**: Array or List of Strings
- **Required**

#### Behavior:
- Create an empty errors array or list
- Iterate through each property name in `requiredProperties`
- For each required property:
  - Check if the property exists and is not null/undefined
  - For string properties, also check that the string is not empty (length > 0)
  - For array or list properties, also check that it is not empty (length > 0)
  - Note: The number 0 and boolean false are considered valid values
  - If the property is missing or invalid:
    - Add an error message to the errors array or list (e.g., "Missing required property: propertyName")
- Return the errors array or list

#### Notes:
- **The plain-string return is deliberate, so don't return `Error` models here.** This method is a developer-facing report of *every* missing property, and every entry describes the same condition: `MISSING_PARAMETER`. A typed model per entry would add a structure with nothing branchable in it, since the message string is the only part that varies. Nothing in the library calls this method anyway. It exists for a developer inspecting their own model. A caller that needs a single branchable typed error uses [getPreflightError()](#getpreflighterror) instead.

---

### toObject(`recursive`, `excludeNulls`)

#### Purpose:
Converts this model to a simple object or dictionary. Used for both JSON serialization and data copying/importing between models.

#### Parameters:
`recursive`
- **Type**: Boolean
- **Description**: If true, recursively converts nested BaseObject instances to simple objects using their `toObject()` method
- **Optional**
- **Default Value**: **true**

`excludeNulls`
- **Type**: Boolean
- **Description**: If true, excludes null/undefined properties from the output (standard JSON convention)
- **Optional**
- **Default Value**: **true**

> Both default to **true**, so a bare `toObject()` is already wire-ready: a recursively
> flattened object with nulls excluded, which is exactly what gets sent to the gateway. The
> callers that want anything else say so explicitly, like the `toObject(false, false)` used for
> model-to-model copying in `importFromObject`, where every declared property has to be present.

#### Returns:
`object`:
- **Description**: An object or dictionary containing this model's property values
- **Type**: Object or Dictionary
- **Required**

#### Notes:
- For JSON serialization: use `toObject(true, true)` to get a recursively flattened object with nulls excluded
- For data copying: use `toObject(true, false)` or `toObject(false, false)` to preserve null/undefined values
- This method is useful when you need to pass model data to `importFromObject()` in strict typed languages, avoiding type checking complexities.
- Warning: If your model structure contains circular references (object A contains B, and B contains A), `recursive=true` will recurse forever. Keep your model structures acyclic.

#### Behavior:
- Create a new, empty object or dictionary to hold the output. Call it `output`
- Iterate through each property name in `propertyNames`
- For each property:
  - Get the value of this property
  - If `excludeNulls` is true and the value is null/undefined:
    - Skip this property (don't include it in output)
    - Continue to next property
  - If `recursive` is true and the value is a BaseObject instance:
    - Call `toObject(recursive, excludeNulls)` on that instance and store the returned object or dictionary under this property name in `output`
  - Else if `recursive` is true and the value is an array or list:
    - Create a new, empty array or list
    - For each item in the value:
      - If item is a BaseObject instance, append the result of calling `toObject(recursive, excludeNulls)` on it
      - Otherwise, append the item as-is
    - Store the new array or list under this property name in `output`
  - Otherwise:
    - Store the value as-is under this property name in `output`
- Return `output`

---

### toJsonString()

#### Purpose:
Converts this model to a JSON-formatted string using platform-specific JSON encoding methods.

#### Parameters:
None.

#### Returns:
`jsonString`:
- **Description**: A JSON-formatted string representation of this model
- **Type**: String
- **Required**

#### Notes:
- This method relies on platform-specific JSON encoding functionality (such as `JSON.stringify()`, `json.dumps()`, `JsonConvert.SerializeObject()`, etc.).
- Use the appropriate JSON encoder for your programming language/platform.
- If JSON encoding fails (e.g., due to unsupported types), let the platform's JSON encoder throw its native error.

#### Behavior:
- Call `prepareForJson()` to get a recursively flattened object with nulls excluded
- Use your platform's JSON encoder to convert the object to a JSON string
- Return the JSON string

---

### prepareForJson()

#### Purpose:
Prepares an object representation of this model for JSON serialization, with all nested objects flattened and null values excluded.

#### Parameters:
None.

#### Returns:
`object`:
- **Description**: A recursively flattened object or dictionary with null values excluded, ready for JSON encoding
- **Type**: Object or Dictionary
- **Required**

#### Notes:
- This method is called internally by `toJsonString()` before platform-specific JSON encoding.
- Container objects (like Response, Request, Execute) need access to this method to serialize nested objects.
- Subclasses can override this method to customize the object structure before JSON serialization.

#### Behavior:
- Call `toObject(true, true)` to get a recursively flattened object with nulls excluded
- Return the resulting object

---

### toJSON()

#### Purpose:
Hook for platforms whose JSON encoder looks for a serialization method on the object.

#### Parameters:
None.

#### Returns:
The same object `prepareForJson()` returns.

#### Notes:
- Only implement this if your platform's JSON encoder honors that kind of hook. JavaScript and ActionScript both look for `toJSON`. If yours doesn't, skip it, since `toJsonString()` already covers the explicit path.
- Where it does apply, it's worth having. It means a model nested inside a plain structure serializes correctly when the whole structure gets encoded in one call, without the caller having to flatten it first.

#### Behavior:
- Return the result of `prepareForJson()`

---

## Testing whether a value is a model, or has an optional method

A few places in this library test for a capability rather than assuming it:

- **Is this property value one of our models?** `toObject()` and `prepareForJson()` need to know this when they recurse: call `toObject()` on a nested model, and copy anything else as-is.
- **Does the session model provide `clearSessionData()`?** If your models make it optional, [AppState: clearSession()](NewgroundsIO.AppState#clearsession) should only call it when it's there.
- **Does the platform's JSON encoder call a hook on the object?** [toJSON()](#tojson) is only worth adding when it does.

**Prefer a type or interface check.** Every model here extends `BaseObject`, so "is this one of our models" is best asked as `value is BaseObject`, or whatever the equivalent interface test is in your language. That's what the `toObject()` behavior above assumes. Only fall back to testing whether *the name is callable* when there's no shared type to test against, like a lone optional method that belongs to no interface. Use a function-type test, `callable(...)`, `respondsTo`, reflection, or whatever your platform provides.

**Do not test whether the property or key merely exists.** Asking "does the object have a member by this name" is a different question. In JavaScript that's `hasOwnProperty`, and most languages have some equivalent. On many platforms it gives you the wrong answer:

- Where methods live on the class or prototype rather than on each instance, a test for an *own* member reports a perfectly callable method as **missing**. The capability gets silently skipped, serialization quietly stops, and nothing raises an error.
- Where that same kind of test instead reports every inherited member as present, it can never tell a real capability apart from something the base class merely declares. Uselessly permissive.

A callability or type check gives you the same answer on every platform.
