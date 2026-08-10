# BaseResult

## Namespace:
`NewgroundsIO.models`

## Overview

The **BaseResult** class extends **BaseObject** and serves as the parent class for all result models in the Newgrounds.io library. Every component has a corresponding result model that extends this class, wrapping the server response data.

As a subclass of BaseObject, all result models have:
- `objectType` set to "result"
- Access to all BaseObject methods (`importFromObject()`, `toObject()`, `castValue()`, etc.)
- Inherited validation and serialization functionality

This class adds result-specific properties for success/error handling and serves as the container for component-specific response data.

See the [Model Generation](Model-generation.md) guide for more information about creating specific result models.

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
- **Consistent Results** - Provides standard properties for all component results
- **Error Handling** - Built-in support for component execution errors
- **Response Data Container** - Wraps component-specific response data alongside success/error information

---

## Inherited Abstract Properties
These properties are inherited from BaseObject and must be defined by classes that extend BaseResult.

### objectName
- **Type**: String
- **Description**: The identifier name of the result, matching the component name (e.g., "Medal.unlock", "App.checkSession", "ScoreBoard.postScore")
- **Required**
- **Notes**: Must be unique per result within the "result" objectType. Should match the corresponding component's objectName.

### objectType
- **Type**: String
- **Value**: "result" (always)
- **Description**: Identifies this model as a result type
- **Required**

### propertyNames
- **Type**: Array/List of Strings
- **Description**: List of property names specific to this result (should include the result-specific properties plus the standard BaseResult properties like `success` and `error`)
- **Required**
- **Notes**: Some languages can extract these automatically from class definitions.

### requiredProperties
- **Type**: Array/List of Strings
- **Description**: List of property names that must be set for this result to be valid
- **Default Value**: Empty array
- **Notes**: Typically, `success` is required for all result models.

### castTypes
- **Type**: Object/Dictionary
- **Description**: Maps property names to their expected data types or model classes
- **Notes**: Some languages can derive types automatically.

### core
- **Type**: `NewgroundsIO.Core`
- **Description**: Reference to the core object instance
- **Default Value**: null
- **Notes**: May be needed for advanced result processing.

---

## Properties
These properties are common to all result models.

### success
- **Type**: Boolean
- **Description**: Indicates whether the associated component executed successfully
- **Default Value**: false (initial value before server response)
- **Notes**: 
  - If true, the component executed without errors and result data should be available
  - If false, the `error` property should contain error details
  - Some components may return `success=true` with limited data if partial success occurred
  - This value is always set by the server response; the default is only used during initialization

### error
- **Type**: `NewgroundsIO.models.objects.Error` or null
- **Description**: Contains error information if the component execution failed
- **Default Value**: null
- **Notes**: 
  - Should only be present when `success` is false
  - This is a full Error model instance with properties like `code` and `message`, not a plain object
  - Will be automatically cast to an Error model instance via `castValue()` when importing from server response
  - May be null even when `success` is false if error details are unavailable from the server

---

## Result Data Properties

### Component-Specific Properties

Each result model that extends BaseResult will define additional properties specific to its component's response data. For example:

- **Medal.unlock result**: May include `medal` (the unlocked medal object) and `medal_score` (updated score)
- **App.checkSession result**: May include `session` (the session object)
- **ScoreBoard.getScores result**: May include `scores` (array of score objects), `user` (user object), etc.

These properties should be defined in the individual result model documentation and included in the `propertyNames` list.

---

## Validation

### Result-Specific Validation

When implementing result models that extend BaseResult, consider these validation rules:

1. **Success Required**: The `success` property should always be present and set (typically in `requiredProperties`)
2. **Error Consistency**: If `success` is false, verify that `error` is present during validation
3. **Data Availability**: If `success` is true, ensure expected result data properties are present and valid
4. **Null Handling**: Result data properties may be null or missing depending on the component's response

---

## Notes

### Implementation Considerations

- All result models should set `objectType` to "result" in their definition
- Result models are typically populated by `core.executeComponent()` after receiving the server response
- The `objectName` for a result should match its corresponding component (e.g., component "Medal.unlock" → result "Medal.unlock")
- When creating custom result models, include all potential response properties from the server in `propertyNames`
- Use the inherited `hasValidProperties()` and `getValidationErrors()` methods to validate result data before using it
- Results are created and populated automatically - developers typically only read from them, not create them manually
- Consider treating result objects as read-only after population to avoid unexpected behavior
- If you need to modify result data, create a new object or use `toObject()` to get a mutable copy
