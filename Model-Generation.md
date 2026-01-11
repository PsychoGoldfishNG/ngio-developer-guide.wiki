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

There are 2 object models that will benefit from some special treatment, and one you shouldn't actually need:

#### Execute

The Execute object is used to format any component data being sent to the server.  This object is responsible for formatting component data to the expected format on the server.

You should add a function to attach an actual component model, like _setComponent(componentObject)_ or _attachComponent(componentObject)_ (use whatever naming convention best suits your platform).

The API will also accept an array of formatted component objects, so you could consider a way to handle that.  Perhaps a _setComponetArray(componentArray)_ method for attaching the whole array at once, and/or an _addComponentToArray(componentObject)_ to add them one by one.  These aren't really necessary, but would cover the full capabilities of the API.

The API needs to know the name of each component being executed, and what properties to execute with, so you will need to override the default **toJsonObject** method to ensure everything is formatted correctly.

Each formatted object should have two properties:

 * First is the **component** property, which is the name of the component, ie *Medal.unlock*. You can pull this with the component object's **getObjectName** method.
 * Second is the **parameters** property, which is an object containing all of the appropriate properties from the component object.  You can pull this with the component's **toJsonObject** method.

Once you have constructed a formatted object, you will need to check if the component's **isSecure** property is true.

If it's not secure, you can just use the formatted object as-is.

If it IS secure, you will need to make a new object with a single property: **secure**

The value of this property will be your formatted object as an encrypted/encoded string.  You can get this using **core.encrypt(formattedObject)**.

If you choose to support multiple components, you would start with an empty array and just push formatted/secured objects for each component, then return the array.  Otherwise, you can just return the formatted/secured object.

#### Result

While there is a model definition for this object, it's not really intended to be used.  Response objects have a generic 'result' value that should be converted to the specific result model associated with the component.

#### Response

This model has a **result** property.  When filling this value, you should use the actual result model that corresponds to the calling component.  If you have an Object Factory, this will be the place to use it.  That does make this a mixed type value, which will always be a subclass of **baseComponent**, so be sure to account for that with any strict typing.

## Suggested Heplers for Object Models

Some models would benefit from adding extra methods.  Consider adding the following:

#### Medal
 * *unlock* - This would be a wrapper for firing the Medal.unlock component using this medal's properties.  It could also check if the medal is already unlocked to avoid unnecessary calls. Call an optional callback component is finished.

#### SaveSlot
 * *hasData* - Any save slot with an empty *url* property has no data.  You can use this method as a wrapper for checking that.
 * *clear* - Use this as a wrapper for firing the CloudSave.clear component.  Call an optional callback when the component is finished.
 * *loadRaw* - Use this to pull the content from the web, via the SaveSlot's *url* property.  Call an optional callback when data has downloaded.
 * *load* - Use this to run the *loadRaw* function and convert the string data to whatever structure your platform uses.  Call an optional callback when the data is ready.
 * *setDataRaw* - Use this as a wrapper for firing the CloudSave.setData component.  Call an optional callback when component is complete.
 * *setData* - Use this to convert structured data to a string format and run the *saveRaw* function.  Call an optional callback when everything is complete.

#### ScoreBoard
 * *getScores* - Use this as a wrapper for firing the ScoreBoard.getScores component.  Take a 'filters' object, and call a callback when the component completes.  The filter object can contain any of the properties the ScoreBoard.getScores component can use.  Maybe add some validation to ensure the filter values are correct.
 * *postScore* - Use this as a wrapper for firing the ScoreBoard.postScore component.  Take a 'value', an optional 'tag' and call an optional callback when the component is completed.

## Next

[Now that you have everything you need to use the API, let's simplify things with a Wrapper Object!](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/Wrapper-Object-(NGIO))