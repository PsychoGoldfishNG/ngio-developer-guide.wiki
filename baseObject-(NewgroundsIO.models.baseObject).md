# baseObject

Methods and properties used by ALL model classes can be defined in here.

## Abstract Properties

These are some helpful properties that can be assigned by your actual model classes, and read when converting to and from JSON formats.

 * **objectName** (string) - The stub name of the object, ie "user", "Medal.unlock", ect.
 * **propertyNames** (array) - A list of properties your model should have. (Some languages can just pull these from the object definition, so use as needed)
 * **requiredProperties** (array) - A list of properties that should be defined for an object to be considered valid.
 * **castTypes** (object) - An object of property name, data type pairs.
 * **core** (NewgroundsIO.core) - A reference to the core object (useful when you need access to it's app ID and encoding/encryption methods).

## Shared Functions

### fillProperties

A method used to fill in properties from a decoded JSON object and cast them to the appropriate type and model. Uses one parameter:

 * **properties** (object) - A properties object you can parse and assign appropriate localized values to.

You will want to parse each key in the properties object, and run them through the **castValue** method.

### castValue

A method used to cast a property to the correct value type.  Should have 2 parameters:

 * **propertyName** (string) - The name of the property you want to set.
 * **value** (mixed) - The value to cast.

Compare the property name against your castTypes array and either assign to a native type, or create a model instance as needed.  You may need to add a secondary handler for casting to typed arrays.

### hasValidProperties

Call this to see if all the required properties have been set.  Should return a boolean.

### getValidationErrors

Call this to get a list of missing property errors.

### toJsonObject

Call this to return a native object representing this model that can be easily converted to a JSON string.  This should also reursively convert any properties that are other object models.

Should return an object/dictionary/whatever your language calls it...

Note: we'll do a slight override of this method in the **baseComponent** class, which will need to do encryption in some cases.

### toJsonString

Essentially just calls toJsonObject then encodes the result to a JSON string.

## Next

[[Now we can extend this to make a baseComponent class](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/baseComponent-(NewgroundsIO.models.baseComponent))]
