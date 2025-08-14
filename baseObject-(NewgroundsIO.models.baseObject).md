# baseObject

Methods and properties used by ALL model classes can be defined in here.

## Abstract Properties

These are some helpful properties that can be assigned by your actual model classes, and read when converting to and from JSON formats.

 * **objectName** (string) - The stub name of the object, ie "user", "Medal.unlock", ect.
 * **propertyNames** (array) - A list of properties your model should have. (Some languages can just pull these from the object definition, so use as needed)
 * **requiredProperties** (array) - A list of properties that should be defined for an object to be considered valid.
 * **core** (NewgroundsIO.core) - A reference to the core object (useful when you need access to it's app ID and encoding/encryption methods).