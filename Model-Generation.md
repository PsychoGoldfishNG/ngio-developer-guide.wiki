## Official JSON Document

On the [Newgrounds.IO](https://www.newgrounds.io) site, we host a JSON document that outlines the structure of object models, and component models (including the structure of their corresponding result objects).

You can find this document at [https://www.newgrounds.io/help/objects_and_components.json](https://www.newgrounds.io/help/objects_and_components.json).

The structure of this document will be outlined below.

## Model Generation Tool

We have a NodeJS app you can install into your library project at [https://github.com/PsychoGoldfishNG/ngio-object-model-generator](https://github.com/PsychoGoldfishNG/ngio-object-model-generator)

This works by downloading an up-to-date copy of the model document and processing Extended JavaScript templates to generate code files for your library.

You will still need to write your base classes from the ground up, but this will save you some work modeling everything out, and you can re-run it to easily model new features as they are added.

Read the documentation for this tool for more information on how things are structured and rendered.

If you are unable to run the NodeJS application, you can always try processing the JSON file yourself...

## Generating From The JSON Document

If you want to write your own model generator using the official JSON document, you'll need to understand how the document is structured.

First, we are assuming you know what JSON is and how to parse it in your generator code.

Once parsed, you will have a single, top-level object with 2 properties:

 * **objects** - An object containing all our general object models. (things like users, medals, etc)
 * **components** - An object containing all our component models, and their corresponding result models.

Let's dig a little deeper.

### objects

The objects property contains several objects keyed by their object name.  In this document, object names use CapitalizedCamelCase (first letter is always capitalized).

Keys in this property will be things like **User**, **Error**, **Medal**, **ScoreBoard**, etc.

Each of these objects can have the following keys:

 * **description** (string) - A text description of the object itself.
 * **properties** (object) - An object keyed by the properties this object model should have, with values providing type details, comments, etc.
 * **notes** (string) - Additional notes on how this object may be used.  This property may be missing from objects that have no extra notes.

Both the **description** and **notes** values may reference other object models. These references are all prefixed with a # (hash) so you can run string replace functions to format these to whatever namespace/prefix paths you use for object models.

#### Property Objects

Each property object will have a set of values you can use to add comment descriptions, apply type-checking, and so on.

 * **description** (string) - A text description of what the property is for. May refer to other models using a # (hash) prefix.
 * **required** (boolean) - If present, this value must be set for the object to be considered valid.
 * **not_required_if** (string) - If this is set, this property will not be required if the matching property has been set (currently used by the Execute model).
 * **not_used_if** (string) - If this is set, this property should not be included when encoding if the matching property has been set (currently used by the Execute model).
 * **type** (string) - If present, this will be the native type to cast this value to: 'string', 'int', 'float', 'boolean', 'object' or 'mixed'
 * **object** (string) - If present, values should be cast to one of our object models. These look like "User", "Medal", "ScoreBoard", etc...
 * **array** (object) - If present, this can be cast to a typed array.  This object may have the following properties"
   * **type** (string) - If present, this will be the native type to cast array values to: 'string', 'int', 'float', 'boolean', 'object' or 'mixed'
   * **object** (string) - If present, array values should be cast to one of our object models. These look like "User", "Medal", "ScoreBoard", etc...

Some objects may have an **array** property AND a **type** or **object** property.  In these cases, the value can be cast to either a flat type/model object OR an array of that type or object.

In your model classes, you may want to store each case as a separate value, with separate getters, and possibly include an _propertyIsArray()_ method to differentiate.  Stricter languages may benefit from this type of separation.

For example, the **NewgroundsIO.models.objects.Request** model can set the **execute** property to either a component model instance, or an array containing multiple component instances.  Your class could have 3 methods to help with this: _executeIsArray()_, _getExecute()_ and _getExecuteArray()_.  You may also need to override the _toJsonObject()_ method to include the appropriate value for encoding.

## Special Objects

There are 2 object models that will benefit from some special treatment:

#### Execute

The execute object is a sort of wrapper for a component model object.  In the JSON document, it has a **component** property that should encode to a string, representing the component string the API expects, and a **parameters** property that should contain all of the properties from the component model object.

This class would benefit from a function to attach an actual component model, like _setComponent(componentObject)_ or _attachComponent(componentObject)_.
Then you can extract componentObject.objectName and set it to the Execute object's **component** property.  You can also extract componentObject.toJsonObject and apply that to the Execute object's **parameters** property.

This object IS capable of accepting an arrays for **parameters** as well, allowing you to execute the same component multiple times with different parameter sets.  To support this, you could also consider adding _setComponentArray(componentObjectArray)_ or _attachComponentArray(componentObjectArray)_ methods, and iterate the array into a new array with the values of each component's _toJsonObject()_ result.

However you set this up, this object needs to convert component information to fit inside this Execute object.

#### Result

While there is a model definition for this object, it's not really intended to be used.

#### Response

This model has a **result** property.  When filling this value, you should use the actual result model that corresponds to the calling component.