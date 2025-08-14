# Core Object

Our core object class will be namespaced to **NewgroundsIO.core**

## Public Properties

You will need to be able to create a core instance and assign it 2 properties:

 * **app_id** (String) - The App ID of your game project from your API Tools page.
 * **encryption_key** (String) - The Base64-encoded encryption key provided on your API Tools page.

## Public Methods

Your core object should have the following public methods:

### queueComponent

Adds a component to a queue to be executed in a single call.  Should take 1 parameter:

 * **component** (some Component Model) - A component model instance with all the required properties already set.

### executeQueue

Executes any queued components. Should take 1 or 2 parameters:

 * **callback** (Function(results Array)) - A function to execute when the server responds, passing an array of result objects as the only property.
 * **thisArg** (Object) _optional_ - The object to use for the _this_ context inside the callback function (in languages that work this way).

### executeComponent

Executes a single component. Should take 2 or 3 parameters:

 * **component** (some Component Model) - A component model instance with all the required properties already set.
 * **callback** (Function(result)) - A function to execute when the server responds, passing the appropriate result object as the only property.
 * **thisArg** (Object) _optional_ - The object to use for the _this_ context inside the callback function (in languages that work this way).
