# BaseObject

## Namespace:
`NewgroundsIO.models`

## Overview

The **BaseObject** class is the parent class for all model objects in the Newgrounds.io library. It serves as the main point for:
- **Serializing to/from JSON**: Converting between model instances and JSON-compatible objects
- **Validating required properties**: Ensuring models have all necessary data before use
- **Strict typing for ambiguous models**: Providing type safety when working with dynamic or loosely-typed data

All object, component, and result models extend this class to inherit shared functionality for property management, validation, and JSON serialization.

See the [Model Generation](Model-generation.md) guide for more information about creating specific object models.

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
- **Type**: Array/List of Strings
- **Description**: A list of property names this model should have. Used to iterate objects when importing data.
- **Notes**: Some languages can extract these from class definitions automatically. You may be able to do that instead of needing this list.

### requiredProperties
- **Type**: Array/List of Strings
- **Description**: A list of property names that must be set for the object to be valid
- **Default Value**: Empty array

### castTypes
- **Type**: Object/Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Used by `castValue()` to ensure proper type conversion. Some languages can derive types from class definitions, prototypes, or reflection. You may be able to use those features instead of manually defining this map.

### core
- **Type**: `NewgroundsIO.Core`
- **Description**: Reference to the core object instance
- **Default Value**: null
- **Notes**: Provides access to app ID and app state values, along with encoding, encryption and networking methods.

---

## Public API
These are methods other scripts can access.

### importFromObject(`importObject`, `preserveObjects`)

#### Purpose:
Imports property values from another object into this model, with automatic type casting for all values. Accepts either a simple object/dictionary (such as decoded JSON) or an instance of the same model class.

#### Parameters:
`importObject`
- **Type**: Object/Dictionary OR an instance of the same model class
- **Description**: The source object to import properties from
- **Required**

`preserveObjects`
- **Type**: Boolean
- **Description**: If true, updates existing nested BaseObject instances instead of replacing them (useful for observer patterns where references must be maintained)
- **Optional**
- **Default Value**: false

#### Returns:
Nothing.

#### Notes:
- This method should throw an error if `importObject` is neither a simple object/dictionary nor an instance of the same model class.
- In strict typed languages, you may need to check the type of `importObject` using reflection, type checking, or instanceof operators.
- All values are cast through `castValue()` to ensure type safety, even when copying from another model instance.
- When importing from a BaseObject instance, the method should verify it's the same subclass by comparing `getFullObjectName()` results (e.g., can't import a component.Medal.unlock into an object.Medal).
- Properties in `importObject` that are not in this model's `propertyNames` list are ignored.
- When `preserveObjects` is true, nested BaseObject properties maintain their object references for observer pattern support. Arrays are still replaced entirely.
- When using `preserveObjects=true`, ensure nested objects are already initialized. Null nested properties will be replaced with new instances via `castValue()`.
- When preserving nested objects, type matching is verified via `getFullObjectName()` before importing to prevent type mismatches.

#### Behavior:
- If `importObject` is null or undefined, throw an error

- If `importObject` is a BaseObject instance:
  - Verify that it is the same subclass as this object by comparing `getFullObjectName()` results
  - If the values don't match, throw an error (e.g., "Cannot import object.User into object.Medal" or "Cannot import component.Medal.unlock into result.Medal.unlock")
  - Call `importObject.toObject(false, false)` to get a simple object with all properties preserved
  - Use the returned object as the source for the remaining steps

- If `importObject` is not a BaseObject instance:
  - Verify it is a simple object/dictionary (basic key-value structure)
  - If it's neither, throw an error

- Iterate through each property name in `propertyNames`
- For each property:
  - Check if the property exists in `importObject` (the key is present, even if the value is null/undefined)
  - If the property does not exist in `importObject`:
    - Skip this property (leave the current value unchanged)
    - Continue to next property
  - Get the value from `importObject` for that property name
  
  - If `preserveObjects` is true:
    - Check if this model's property is already a BaseObject instance AND not null
    - Check if the incoming value is a simple object/dictionary (not an array, not null/undefined)
    - If both conditions are true:
      - Verify the existing property and incoming value have compatible types by checking if the incoming value has an `objectName` field that matches the existing property's expected type (based on `castTypes`)
      - If types are incompatible, log a warning and fall through to use `castValue()` to replace the object
      - Otherwise, call `importFromObject(value, preserveObjects)` on the existing property instance (recursively preserving nested objects)
      - Continue to next property (skip the castValue call below)
  
  - Call `castValue(propertyName, value)` to get the properly typed value
  - Assign the returned value to the corresponding property on this model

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
- This is the recommended method for checking if two models are the same type when importing.
- The format should be consistent across all implementations (recommend "objectType.objectName").

#### Behavior:
- Concatenate `objectType`, a period ("."), and `objectName`
- Return the resulting string (e.g., "object.User", "component.Medal.unlock", "result.App.checkSession")

---

### castValue(`propertyName`, `value`)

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
The value cast to the appropriate type (native type, model instance, or array).

#### Notes:
- In strict typed languages, you may need to perform additional casting on the returned value when assigning it to strongly-typed properties.
- The return type may vary based on the cast type definition, so handle accordingly.

#### Behavior:
- If `value` is null or undefined, return it as-is (allows clearing properties)

- Look up `propertyName` in the `castTypes` object
- If no cast type is defined:
  - Return `value` as-is

- If cast type indicates a native type (string, int, float, boolean):
  - Cast and return the value to that native type
  - If casting fails (e.g., "abc" to int), handle according to your language (may throw error, return default, or return null)

- If cast type indicates an object model:
  - If `value` is not a valid object/dictionary, return null or throw an error based on your implementation
  - Create a new instance of that model class
  - Call `importFromObject(value)` on the new instance to populate its properties (always pass false for preserveObjects since this is a new instance)
  - Return the model instance

- If cast type indicates an array:
  - If `value` is not a valid array, return an empty array or null
  - Create an empty array
  - For each item in `value`:
    - Cast the item based on the array's element type definition (the element type should be specified in your `castTypes` definition, such as "Array<Medal>" or similar syntax)
    - Add the cast item to the new array
  - Return the array

- If a property can accept multiple types (such as a single value OR an array), handle this according to your language's type system and the specific cast type definition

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
- The `BaseComponent` class overrides this method to add session validation for components that require user sessions.

#### Behavior:
- Iterate through each property name in `requiredProperties`
- For each required property:
  - Check if the property exists and is not null/undefined
  - For string properties, also check that the string is not empty (length > 0)
  - For array properties, also check that the array is not empty (length > 0)
  - Note: The number 0 and boolean false are considered valid values
  - If any required property is missing or invalid:
    - Return false
- If all required properties are valid:
  - Return true

---

### getValidationErrors()

#### Purpose:
Returns a list of validation errors for missing or invalid required properties.

#### Parameters:
None.

#### Returns:
`errors`:
- **Description**: Array of error messages describing missing or invalid properties, or an empty array if all required properties are valid
- **Type**: Array/List of Strings
- **Required**

#### Behavior:
- Create an empty errors array
- Iterate through each property name in `requiredProperties`
- For each required property:
  - Check if the property exists and is not null/undefined
  - For string properties, also check that the string is not empty (length > 0)
  - For array properties, also check that the array is not empty (length > 0)
  - Note: The number 0 and boolean false are considered valid values
  - If the property is missing or invalid:
    - Add an error message to the errors array (e.g., "Missing required property: propertyName")
- Return the errors array

---

### toObject(`recursive`, `excludeNulls`)

#### Purpose:
Converts this model to a simple object/dictionary. Used for both JSON serialization and data copying/importing between models.

#### Parameters:
`recursive`
- **Type**: Boolean
- **Description**: If true, recursively converts nested BaseObject instances to simple objects using their `toObject()` method
- **Optional**
- **Default Value**: false

`excludeNulls`
- **Type**: Boolean
- **Description**: If true, excludes null/undefined properties from the output (standard JSON convention)
- **Optional**
- **Default Value**: false

#### Returns:
`object`:
- **Description**: An object/dictionary containing this model's property values
- **Type**: Object/Dictionary
- **Required**

#### Notes:
- For JSON serialization: use `toObject(true, true)` to get a recursively flattened object with nulls excluded
- For data copying: use `toObject(true, false)` or `toObject(false, false)` to preserve null/undefined values
- This method is useful when you need to pass model data to `importFromObject()` in strict typed languages, avoiding type checking complexities.
- Warning: If your model structure contains circular references (object A contains B, B contains A), using `recursive=true` will cause infinite recursion. Ensure your model structures are acyclic.

#### Behavior:
- Create an empty result object
- Iterate through each property name in `propertyNames`
- For each property:
  - Get the value of this property
  - If `excludeNulls` is true and the value is null/undefined:
    - Skip this property (don't include it in output)
    - Continue to next property
  - If `recursive` is true and the value is a BaseObject instance:
    - Call `toObject(recursive, excludeNulls)` on that instance and assign the result
  - Else if `recursive` is true and the value is an array:
    - Create a new array
    - For each item in the array:
      - If item is a BaseObject instance, call `toObject(recursive, excludeNulls)` on it
      - Otherwise, add the item as-is
    - Assign the new array
  - Otherwise:
    - Assign the value to the result object as-is
- Return the result object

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
- **Description**: A recursively flattened object/dictionary with null values excluded, ready for JSON encoding
- **Type**: Object/Dictionary
- **Required**

#### Notes:
- This method is called internally by `toJsonString()` before platform-specific JSON encoding.
- Container objects (like Response, Request, Execute) need access to this method to serialize nested objects.
- Subclasses can override this method to customize the object structure before JSON serialization.

#### Behavior:
- Call `toObject(true, true)` to get a recursively flattened object with nulls excluded
- Return the resulting object
