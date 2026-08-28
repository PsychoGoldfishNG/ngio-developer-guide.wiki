# BaseObject

## Namespace:
`NewgroundsIO`

> Note that this is **not** `NewgroundsIO.models`. Keep `models` for generated output
> only — a model generator owns that directory outright and rebuilds it wholesale, which
> is only safe while nothing hand-written lives there. Base classes are hand-written, so
> they sit one level up alongside `Core`, `AppState` and `Errors`.

## Overview

The **BaseObject** class is the parent class for all model objects in the Newgrounds.io library. It serves as the main point for:
- **Serializing to/from JSON**: Converting between model instances and JSON-compatible objects
- **Validating required properties**: Ensuring models have all necessary data before use
- **Strict typing for ambiguous models**: Providing type safety when working with dynamic or loosely-typed data

All object, component, and result models extend this class to inherit shared functionality for property management, validation, and JSON serialization.

See the [Model Generation](Model-Generation.md) guide for more information about creating specific object models.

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

`BaseObject` is the root every model extends — directly for objects like `User` and `Medal`,
and through [BaseComponent](NewgroundsIO.BaseComponent.md) /
[BaseResult](NewgroundsIO.BaseResult.md) for the rest. It supplies import, type-casting and
validation: the casting machinery calls the
[object factory](Model-Generation.md#object-factory-pattern) to build nested models, and
validation raises [Errors](NewgroundsIO.Errors.md) codes.

Build order: step 2 — see [Home → Recommended Build Order](Home.md#recommended-build-order).
Depends only on `Errors`. The factory it casts through does not exist until step 4, but — as
with `Errors` — the class is written first and those call sites resolve once the generator has
run.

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
- **Notes**: Populated by a dedicated branch in `importFromObject()`, **not** through `castTypes` — it exists on every model rather than being declared per-model.

### foreignAppId
- **Type**: String, or null
- **Description**: The App ID this object's data was loaded from, when it came from a **different** app than the one this client is running as. Null for ordinary local data, which is the overwhelmingly common case.
- **Default Value**: null
- **Notes**: Set by NGIO's `loadExternal*` methods, on the returned model and everything nested inside it.

  It exists because a model returned by a cross-app read is otherwise indistinguishable from a local one, while behaving very differently. Cross-app access is **read-only**: no component that writes accepts an `app_id`, so calling one on a foreign object sends that object's id against *your* app.

  Read it through `isForeign()` rather than testing it directly, and see `assertNotForeign()` for how the write methods enforce it.

### parent
- **Type**: `BaseObject`, or null
- **Description**: The model this one is nested inside, if any
- **Default Value**: null
- **Notes**: Used by `getObjectPath()` — and **only** by it. Assigned by `importFromObject()` when this object is built as another model's property. Nothing in the request or response path reads it, so it is safe for debugging and unsafe to build behavior on.

### parentPropertyName
- **Type**: String, or null
- **Description**: The property name this model occupies on its `parent`, with an index for array or list members (`"scores[3]"`)
- **Default Value**: null
- **Notes**: Both this and `parent` must be set for `getObjectPath()` to walk upward. Include the index for array or list members — *"a Score failed to import"* is not an answer when a scoreboard returned a hundred of them.

### objectId
- **Type**: Number
- **Description**: A unique id assigned at construction, from a class-level counter
- **Default Value**: -1 until the constructor runs
- **Notes**: **Debugging only.** Useful for confirming whether you are looking at the same instance or a replacement — which matters when reasoning about the reference-stability contract described under `importFromObject`. Never send it to the server or rely on it for identity in application logic; it is per-run and carries no meaning across sessions.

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
- **Models are expected to override this.** The base return is a fallback, not the intended output — a `Medal` is far more useful as `"Medal #5 - Hard Boiled"` than as `"Medal"`. The generator's per-model partials override it for exactly this reason, so leaving it off the base class breaks every one of those overrides.
- Implement it as whatever your language uses for automatic string conversion (`toString`, `__str__`, `Display`/`ToString`, and so on) so interpolation and log statements pick it up without callers asking.

---

## Public API
These are methods other scripts can access.

### isForeign()

#### Purpose:
Returns true if this object's data was loaded from another app.

#### Parameters:
None.

#### Returns:
Boolean — true when `foreignAppId` is set to a non-empty string.

#### Notes:
Prefer this to testing `foreignAppId` directly. It treats an empty string the same as null, so a stamp that never took cannot read as a foreign object — which would block ordinary **local** writes and break the game.

---

### assertNotForeign(`action`, `consequence`)

#### Purpose:
Refuses a write on an object that was loaded from another app. Called at the top of every write method, before any work is done and before anything is sent, so a mistake surfaces at the call site rather than as a puzzling gateway error later.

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

**Do not call it from reads.** `SaveSlot.loadDataRaw` fetches the absolute URL the server returned with the slot, so it needs no app context and works cross-app unchanged. `ScoreBoard.getScores` forwards the `app_id` instead — see [Model-Generation](Model-Generation).

> **Throw — do not report through the callback.** Calling a write on a foreign object is a programming error, not a runtime condition the caller can recover from. Every write method takes an **optional** callback, so an error delivered that way is silently discarded by exactly the callers most likely to make the mistake.

> **Why this matters most for CloudSave.** Medal and scoreboard ids are globally unique, so a misdirected write is rejected by the gateway — confusing, but harmless. `SaveSlot.id` is a per-app **slot number**, and every app has a slot 1. Writing through a foreign slot therefore **succeeds**, silently overwriting the player's own save data. This check is the only thing standing between a cross-app read and real data loss. Do not skip it as a nicety.

The thrown message should name the object, the app it came from, the method refused and the consequence — a porter's users read that message, not the source:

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
- **This is a full replace, not a patch.** A property the import omits is reset to its default — not left holding whatever value it had. See [Why absent properties reset](#why-absent-properties-reset) for the reasoning, and [Filling absent properties](#filling-absent-properties-the-default-instance) for what "default" means when it cannot be determined.
- A null or undefined `importObject` is **not** an error. Return silently. Model factories routinely construct empty instances by importing null, so throwing here breaks the common path.
- This method should throw an error if `importObject` is a non-null value that is not a simple object or dictionary and not an instance of the same model class.
- In strict typed languages, you may need to check the type of `importObject` using reflection, type checking, or instanceof operators.
- All values are cast through `castToExpectedType()` to ensure type safety, even when copying from another model instance.
- When importing from a BaseObject instance, the method should verify it is the same type — via `getFullObjectName()` or an equivalent same-class check (e.g., can't import a component.Medal.unlock into an object.Medal). This is a **type** comparison, not a positional one — a nested model and a standalone one of the same class must compare equal, or importing a result's `session` into `appState.session` fails.
- Properties in `importObject` that are not in this model's `propertyNames` list are ignored.

#### Behavior:

- If `importObject` is null or undefined, return without doing anything.

- **Resolve the source into a plain object or dictionary.**
  - If `importObject` is a `BaseObject` instance:
    - Verify it is the same type as this object — comparing `getFullObjectName()` results, or an equivalent same-class check where the language supports one reliably. If they differ, throw (e.g. "Cannot import object.User into object.Medal", "Cannot import component.Medal.unlock into result.Medal.unlock").
    - Call `importObject.toObject(false, false)` — **not recursive, nulls included** — and use the returned object as the source for the steps below. Every declared property must be present in it, or the absent-property handling below would wrongly reset properties on a model-to-model copy.
  - Otherwise, verify `importObject` is a plain object or dictionary (a basic key/value structure). If it is neither that nor a `BaseObject` instance, throw.

- **Build the default instance** used to fill absent properties (see [Filling absent properties](#filling-absent-properties-the-default-instance) below). Objects and results get a throwaway instance of their own type, read at property-lookup time rather than hardcoded so this stays correct as the schema changes. Components get `null` here — they are handled by their own branch in the loop.

- **Iterate `propertyNames`.** For each property, test whether it is **present** in the source — test for *missing* specifically, since an explicit `null` is a real value the server sent and must be imported as `null`, not treated as absent.

  - **If present:** read the value, pass it through `castToExpectedType(propertyName, value)`, and assign the result to this model.

    Then **record the child's position**: if the assigned value is a model, set its `parent` to this object and its `parentPropertyName` to this property name; if it is an array or list, do the same for each model in it with the index appended (`"scores[3]"`). Do this **here, not inside `castToExpectedType()`**, so a subclass overriding the cast still gets the links and arrays or lists are handled in one place. This is what makes [getObjectPath()](#getobjectpath) work.

  - **If absent:**
    - If `objectType` is `"component"`: set the property to `null`, unconditionally, and do not consult the default instance (see [Components are the exception](#components-are-the-exception) below).
    - Otherwise, if the default instance was built, assign its value for this property.
    - Otherwise, leave the property at whatever the constructor set. **Do not index into the failed lookup** — on strict platforms that is a null-reference crash on every import that takes this path.

- **After the loop, handle `error` separately.** If the source contains a non-null `error`, build an `Error` model from it through the object factory, assign it, and record its position the same way. `error` is deliberately in neither `castTypes` nor `propertyNames` — it is present on every model rather than declared per-model — so the loop never sees it, and a failed nested `Error` model would otherwise report no path.

#### Why it accepts a model instance

Importing from decoded JSON is the common case. Accepting an instance of the *same* model class is the deliberate one: it is how a cached object is refreshed **in place** rather than replaced.

[AppState](NewgroundsIO.AppState.md) holds long-lived instances — the cached medals, scoreboards and save slots, and the session — that a game's UI binds to and observes. As results arrive, `setValueFromResult()` finds the cached instance whose `id` matches an incoming, already-typed one and calls `cached.importFromObject(incoming)` instead of swapping `cached` out. The instance identity survives, so every reference and observer the game holds stays live; only the field values change.

That is the reason for the same-type branch, and for still routing every value through `castToExpectedType()` when the source is already a model. [Object identity and reference stability](#object-identity-and-reference-stability) below covers which objects get this and how matching works; [AppState → setValueFromResult](NewgroundsIO.AppState.md#setvaluefromresultresultobject) is the full mechanism.

Because this is one of the first classes you build, the payoff is not visible yet — but designing `importFromObject()` to merge into an existing instance now is what lets the observer/cache layer be added later without revisiting it.

#### Why absent properties reset

Server results are complete snapshots, not deltas. If an omitted property kept its previous value, there would be no way to express "this is no longer true" — a medal that stopped being unlocked (session ended, different user signed in) would keep reporting `unlocked = true` forever, because "not mentioned" and "no longer true" look identical on the wire.

The consequence for callers is worth stating plainly: **never use `importFromObject` to apply a partial update.** Anything you leave out is erased.

#### Filling absent properties: the default instance

For an **object** or a **result**, an absent property is set to that model's declared default. Those defaults are read from a throwaway instance built through the object factory, so this code carries no hardcoded values and follows the schema as it changes.

Building that instance is not just `ObjectFactory.CreateObject(objectName, ...)`. That resolves for object models (`"Medal"`, `"Session"`), but a result's `objectName` is a dotted component path (`"Medal.unlock"`) that `CreateObject` has no case for — a naive lookup would silently return nothing and drop every result property to the "leave the constructor value" branch. Dispatch on `objectType`:

- `objectType == "object"` → `ObjectFactory.CreateObject(objectName, null, core)`
- `objectType == "result"` → split `objectName` on its first `.` into `scope` and `method`, then `ObjectFactory.CreateResult(scope, method, null, core)`

If a result's `objectName` has no `.` to split (it should not happen, but the factory cannot split what is not there), return null and let the "leave the constructor value" fallback handle it, like any other failed lookup.

Applying declared defaults to absent result properties is correct precisely because a result is a complete server snapshot (see [Why absent properties reset](#why-absent-properties-reset)): an absent property genuinely means "back to default".

#### Components are the exception

A component is **not** a snapshot. It is built from a developer-supplied *partial* parameter set — usually `ObjectFactory.CreateComponent(scope, method, props, core)`, where `props` holds only what the caller set. An absent optional parameter must stay absent, so `toObject()`'s `excludeNulls` pass drops it from the wire; it must **not** resurface as its type's zero value (`false` for a `Boolean`, `0` for a `Number`).

Neither strategy from the previous section delivers that:

- **Declared defaults** are wrong here for the mirror of the reason they are right for results — there is no snapshot to restore. This is why `buildDefaultInstance()` returns null for components rather than dispatching to `CreateComponent`: a successful lookup there would just copy the fresh instance's field defaults onto every absent property.
- **Leaving the constructor value** produces the same wrong value, because a non-nullable primitive field's own initializer already *is* `false` / `0`.

So the loop gives components a **third branch**: when `objectType == "component"` and a property is absent, set it to `null` outright. This branch is unconditional, runs before the default instance would be consulted, and fully replaces the object/result absent-handling for components — the default-instance lookup plays no part in a component's absent properties. It is what makes `ScoreBoard.getScores({ id: 6510 })`, with `social` never mentioned, drop `social` from the wire instead of sending `social: false`.

**Platform limit:** this is fully effective only where a strictly-typed primitive can hold `null` at runtime (AS2, TypeScript/JavaScript). In ActionScript 3, `null` assigned to a `:Boolean`, `:int`, `:uint`, or `:Number` is silently coerced back to `false` / `0` / `0` / `NaN`, making the branch a harmless no-op for a strictly-typed AS3 primitive. In the current schema that is exactly two properties — `ScoreBoard.getScores.social` and `App.startSession.force`, both booleans. A real wire-drop for those in AS3 would need a nullable/boxed property type, a larger change than this covers. Implement the branch regardless: it is structurally consistent with AS2/TypeScript and fully effective for `String`- and object-typed component properties.

---

### Object identity and reference stability

`importFromObject()` does not preserve object identity: nested models are replaced, not updated in place. **There is no option to change that, and you should not add one.** Preserving identity is not implementable at this layer — it would need the incoming value to carry a type field identifying itself, and server JSON carries none — and identity preservation does not belong here anyway.

The real contract your library should provide:

> Object identity is preserved for AppState's cached collections and for the session. When a result arrives, matching entries are updated in place via `importFromObject()` rather than replaced, so references your UI is holding stay valid. Objects reached any other way may be replaced.

The reason this belongs in AppState rather than here is that preserving a collection requires knowing that incoming medal #5 *is* existing medal #5. `BaseObject` has no concept of identity; AppState matches on `id` and already does this correctly. If you need broader reference stability later, the right shape is an event or observer mechanism, not a flag on import.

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
- **A simple, portable way to test that two models are the same type** — used for the `importFromObject` type check, and handy in logs and error messages. For a plain same-type test it is not the only way: a language with dependable runtime type information can compare classes directly (`instanceof`, `is`, `getClass()`, `getQualifiedClassName()`, …), which is equally correct and often the more idiomatic choice. The model classes are one-to-one with these names, so the two approaches agree — pick whichever suits the platform. Even in a log line, the concrete class name may carry more detail than this string.
- **Where the name earns its keep is across `objectType`.** `component.Medal.unlock` and `result.Medal.unlock` are separate, unrelated classes, but they share the `objectName` `"Medal.unlock"` — which is how [Core](NewgroundsIO.Core.md) pairs a component with the result that comes back for it, and how it builds a preflight failure's result from the component that was refused. A class comparison cannot express that a result "belongs to" a component; the `objectType` / `objectName` split can.
- The format should be consistent across all implementations (recommend "objectType.objectName").
- **This is a type identity, not a location.** The same class reports the same name wherever it sits. For where a model sits in a tree, see [getObjectPath()](#getobjectpath).

#### Behavior:
- Return `objectType`, a period ("."), and `objectName`

So a Medal reports `"object.Medal"` whether it is standalone or nested inside an unlock result — which is exactly what lets `importFromObject` use it as a type check.

> ### ⚠️ Do not fold `parent` into this
>
> `getFullObjectName()` returns a model's **type** (`object.Medal`), not its **path**
> (`result.App.checkSession.session`). The type check in `importFromObject` must compare types,
> never tree position.
>
> A positional comparison breaks session handling: libraries import a nested `result.session`
> **into** the standalone `appState.session`, and comparing by position rejects that as a type
> mismatch.
>
> Keep the two ideas apart. Type identity answers *"may I import this?"*; the path answers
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
- **Never use this for type comparison** — that is `getFullObjectName()`.
- *"A Score failed to import"* is not an answer when a scoreboard returned a hundred of them. This says which one.

| Where the model came from | `getObjectPath()` |
|---|---|
| `new Medal()` | `object.Medal` |
| the `medal` on an unlock result | `result.Medal.unlock.medal` |
| the fourth entry of a `getScores` result | `result.ScoreBoard.getScores.scores[3]` |

#### Behavior:
- **Walk upward; do not recurse.** Nothing should ever build a cycle, but a debugging aid that crashes while you are debugging is worse than useless — and on some runtimes a runaway recursion halts the entire application, not just this call. Cap the walk (64 levels is ample).
- Start with an empty array or list of segments and a cursor at this object
- While the cursor is not null:
  - If it has both a `parent` and a `parentPropertyName`, prepend `parentPropertyName` and move the cursor to `parent`
  - Otherwise prepend the cursor's `getFullObjectName()` — it is the root — and stop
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

The array prefix is exactly `array-of-` — nine characters, stripped by position to get the item type. Do not substitute `Array<Medal>`, `Medal[]`, or any other spelling; nothing parses those.

**`"Array"` is not a model name**, despite looking like one. The generator emits it for a property declared as an array with no element type, and there are two in the current schema: `Execute.parameters` and `Result.data`. Both hold arbitrary component-shaped data that has no model to cast to. The final branch below has to exclude it explicitly, or the factory gets asked for a model class called `"Array"` and the property comes back null.

In practice you will mostly emit the first two. JSON already delivers primitives correctly typed, so it is enough to declare object and array casts only and leave primitives out of the map entirely. Declare them if your language needs the explicit coercion.

#### Behavior:
- If `value` is null or undefined, return null

  This rule is unconditional — it runs before any castType lookup, for every property,
  primitives included, regardless of whether the property is required or has a non-null
  default. **For a statically-typed port, this means a generated property's type must
  include null unless the schema marks it required** — a bare `number`/`boolean` type is a
  claim the code can't back up, since `importFromObject()` can still assign a real `null`
  through this path no matter what the constructor's own default literal is. Keep the two
  questions separate: what a freshly-constructed instance holds (its default literal) is
  independent of what its declared type must allow (null, whenever the schema doesn't
  require the property).

- Look up `propertyName` in the `castTypes` object
- If no cast type is defined:
  - Return `value` as-is

- If cast type is `"string"`:
  - Convert to string and return

- If cast type is `"number"`:
  - Convert to your language's **widest** numeric type and return. Do not truncate to an integer here.
  - To be precise about why: every numeric property in the current schema is declared `int` — there is no `float` anywhere in it, `Score.value`, `Medal.value` and `SaveSlot.timestamp` included — so truncating would not corrupt anything *today*. The cast path stays wide because `"number"` is a single cast type standing in for whatever the schema declares, and widening costs nothing while narrowing silently loses data the day a float appears.
  - **This is about the cast, not about your model property types.** Generate those from the schema's own `int`/`float` distinction, so `Medal.id` stays an integer in your public API rather than becoming a float on the strength of this rule.

- If cast type is `"boolean"`:
  - If the value is a string, return whether it equals `"true"` (case-insensitive)
  - Otherwise convert to boolean and return

- If cast type starts with `"array-of-"`:
  - Take the item type name from the rest of the string
  - Create an empty array or list
  - If `value` is an array or list: for each element, build an instance of the item type from it via the object factory and append. Non-object elements are appended unchanged.
  - Else if `value` is a single object: build one instance and return a one-element array or list. The gateway sends a bare object rather than an array or list when a collection has exactly one member, so this is a normal case, not a defensive one.
  - Else: return an empty array or list

- If cast type is `"Array"`:
  - Return `value` unchanged. This is the uncast pass-through described above — it must be tested **before** the model-name branch below, or the factory is asked for a class named `"Array"`.

- Otherwise the cast type names a model:
  - If `value` is an object (and not an array or list), build an instance of that model from it via the object factory and return it
  - Otherwise return `value` unchanged

#### Always build nested models through the object factory

Every model-building step above goes through the factory, and passes this model's `core` reference along with the data. Both parts matter:

- **The factory** is the only thing that maps a type *name* to a class. Here the name arrives as a runtime string, so there is nothing to resolve it with otherwise. It is also where name collisions are handled: a schema type called `Error` is emitted under a different class name in most languages, but is still looked up as `"Error"`.
- **`core` must be attached before the nested object imports its own data**, or the level below it cannot build *its* nested objects. This is why the factory constructs, assigns `core`, and imports in that order rather than passing data to a constructor.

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

**Derive one from the other rather than writing the rules twice.** Two implementations of the same
check drift apart, and the one that drifts is always the one nothing calls.

---

### getPreflightError()

**Asynchronous**: No

#### Purpose:
Returns *why* this object would be rejected, or null if it is valid.

#### Parameters:
None.

#### Returns:
`error`:
- **Description**: An error describing the first problem found, or null if the object is valid
- **Type**: `NewgroundsIO.models.objects.Error` or null

#### Notes:
- **`Core` calls this before sending**, so a component that cannot possibly succeed is refused without spending a network round trip. See [Core](NewgroundsIO.Core.md) and [BaseComponent](NewgroundsIO.BaseComponent.md).
- A boolean is not enough for that job. When the refusal arrives *instead of* a server response, the caller needs what the server would have given it: a real error object with a code it can branch on.
- **What it returns is an instance of the generated `Error` model** — the same class results carry in their `error` property, not a string or a language-native exception. Most languages reserve `Error`, so that class is usually generated under another name (for example `NgioError`); if you built your models first you already know what yours is called. Build it through [Errors.getError()](NewgroundsIO.Errors.md#geterrorerrorcode-errormessage-appendmessage) rather than constructing it directly — that routes through the object factory, which owns the schema-name-to-class mapping.
- **Use the code the gateway would have used** — `MISSING_PARAMETER` (102) for an absent required property. A locally-refused call should be indistinguishable from a server-refused one apart from its speed.
- Not the same as [getValidationErrors()](#getvalidationerrors), despite the names. That one lists *every* missing property as a plain string, for a developer reading a report; this returns the *first* problem as a real error model, for a caller reading a refusal. If those names are too close in your language, rename this one — but keep both behaviors.

#### Behavior:
- Iterate through each property name in `requiredProperties`
- For each required property:
  - Check if the property exists and is not null/undefined
  - For string properties, also check that the string is not empty (length > 0)
  - For array or list properties, also check that it is not empty (length > 0)
  - Note: The number 0 and boolean false are considered valid values
  - If any required property is missing or invalid:
    - Return a `MISSING_PARAMETER` error — an `Error` model built via `Errors.getError(Errors.MISSING_PARAMETER, ...)` — whose message **names this object and the property**. "Missing a required parameter" on its own sends a developer reading their whole call site rather than the one line that is wrong.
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
- **The plain-string return is deliberate — do not return `Error` models here.** This method is a developer-facing report of *every* missing property, and every entry describes the same condition, `MISSING_PARAMETER`. A typed model per entry would add a structure with nothing branchable in it: the message string is the only part that varies. Nothing in the library calls this method; it exists for a developer inspecting their own model. A caller that needs a single branchable typed error uses [getPreflightError()](#getpreflighterror) instead.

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

> Both default to **true**, so a bare `toObject()` is already wire-ready — a recursively
> flattened object with nulls excluded, which is what gets sent to the gateway. The callers
> that want the other behavior say so explicitly: `toObject(false, false)` for model-to-model
> copying in `importFromObject`, where every declared property must be present.

#### Returns:
`object`:
- **Description**: An object or dictionary containing this model's property values
- **Type**: Object or Dictionary
- **Required**

#### Notes:
- For JSON serialization: use `toObject(true, true)` to get a recursively flattened object with nulls excluded
- For data copying: use `toObject(true, false)` or `toObject(false, false)` to preserve null/undefined values
- This method is useful when you need to pass model data to `importFromObject()` in strict typed languages, avoiding type checking complexities.
- Warning: If your model structure contains circular references (object A contains B, B contains A), using `recursive=true` will cause infinite recursion. Ensure your model structures are acyclic.

#### Behavior:
- Create a new, empty object or dictionary to hold the output — call it `output`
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
- Implement this only if your platform's JSON encoder honors such a hook (JavaScript and ActionScript both look for `toJSON`). If yours doesn't, skip it — `toJsonString()` already covers the explicit path.
- Where it does apply it is worth having: it means a model nested inside a plain structure serializes correctly when the whole structure is encoded in one call, without the caller having to flatten it first.

#### Behavior:
- Return the result of `prepareForJson()`

---

## Testing whether a value is a model, or has an optional method

A few places in this library test for a capability rather than assuming it:

- **Is this property value one of our models?** `toObject()` and `prepareForJson()` need this when they recurse — call `toObject()` on a nested model, copy anything else as-is.
- **Does the session model provide `clearSessionData()`?** It is optional; [AppState → clearSession()](NewgroundsIO.AppState.md#clearsession) calls it only when it is there.
- **Does the platform's JSON encoder call a hook on the object?** [toJSON()](#tojson) is only worth adding when it does.

**Prefer a type or interface check.** Every model here extends `BaseObject`, so "is this one of our models" is best asked as `value is BaseObject` (or the equivalent interface test) — that is what the `toObject()` behavior above assumes. Only when there is no shared type to test against — a lone optional method that belongs to no interface — fall back to your language's test for whether *the name is callable*: a function-type test, `callable(...)`, `respondsTo`, reflection, whatever your platform provides.

**Do not test whether the property or key merely exists.** Asking "does the object have a member by this name" (in JavaScript that is `hasOwnProperty`; most languages have some equivalent) is a different question, and on many platforms it gives the wrong answer:

- Where methods live on the class or prototype and not on each instance, an existence-of-*own*-member test reports a method that is perfectly callable as **missing** — so the capability is silently skipped, serialization quietly stops, and nothing raises an error.
- Where the same kind of test instead reports every inherited member as present, it can never separate a real capability from something the base class merely declares — uselessly permissive.

A callability or type check gives the same answer on every platform.
