# baseComponent

Methods and properties used by component models go in here.

## Abstract Properties

These are some helpful properties to aid in formatting and validating component models.

 * **isSecure** (boolean) - If true, this component should be encrypted when converted to JSON.
 * **requiresSession** (boolean) - If true, you need an active user session for this component to do anything.
 * **isRedirect** (boolean) - If true, this component is meant t be loaded in a new browser tab, and redirects to a web URL.

## Next

[[Let's give the same treatment to a baseResults class](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/baseResult-(NewgroundsIO.models.baseResult))]