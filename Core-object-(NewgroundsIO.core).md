# Core Object

Our core object class will be namespaced to **NewgroundsIO.core**

## Required Public Properties

You will need to be able to create a core instance and assign it 3 properties:

 * **app_id** (string) - The App ID of your game project from your API Tools page.
 * **encryption_key** (string) - The Base64-encoded encryption key provided on your API Tools page.
 * **debug** (boolean) - Set to true to enable debug mode.

## Additional Public Properties

You should also have a few properties for storing things that get returned from the server. This will avoid any unnecessary lookups after you have loaded things once.

 * **session** (NewgroundsIO.models.object.Session) - The user's session in an object with their session ID and any loaded user data.
 * **currentVersion** (string) - The current version of your game as returned by _App.getCurrentVersion_.
 * **clientDeprecated** (boolean) - Will be true if the version sent with _App.getCurrentVersion_ doesn't match the current version string.
 * **hostApproved** (boolean) - Will be true if the host sent with _App.getHostLicense_ is approved by your Game Protection settings.
 * **saveSlots** (Array of NewgroundsIO.models.object.SaveSlot objects) - Used to store results of _CloudSave.loadSlots_ component.
 * **medals** (Array of medal objects) - Used to store results of _Medal.getList_ component.
 * **scoreBoards** (Array of NewgroundsIO.models.object.ScoreBoard objects) - Used to store results of _ScoreBoard.getBoards_ component.
 * **medalScore** (integer) - The user's total medal points, loaded with _Medal.getMedalScore_ or when a medal is unlocked.

## Public Methods

Your core object should have the following public methods:

### queueComponent

Adds a component to a queue to be executed in a single call.  Should take 1 parameter:

 * **component** (some Component Model) - A component model instance with all the required properties already set.

### executeQueue

Executes any queued components. Should take 1 or 2 parameters:

 * **callback** (Function(resultsArray)) - A function to execute when the server responds, passing an array of result objects as the only property.
 * **thisArg** (Object) _optional_ - The object to use for the _this_ context inside the callback function (in languages that work this way).

### executeComponent

Executes a single component. Should take 2 or 3 parameters:

 * **component** (some Component Model) - A component model instance with all the required properties already set.
 * **callback** (Function(result)) - A function to execute when the server responds, passing the appropriate result object as the only property.
 * **thisArg** (Object) _optional_ - The object to use for the _this_ context inside the callback function (in languages that work this way).

## Private/Other Methods

Under the hood, you can make all of the above methods work however you prefer, but this is what we recommend:

### saveSession

Saves a session string to localStorage/cookie/etc.  Call this anytime you receive a Session object where the remember property is true. Should take 1 parameter:

 * **session** (NewgroundsIO.models.objects.Session)

### clearSession

Clear a saved session object.  Call this when _App.endSession_ is called, or a session object returns where expired is true.

### encrypt

Encode a model object to a JSON string then encrypts that to a base64 string.  We suggest your model objects have a toJsonString method you can call to get them as a JSON string, but you could also make a method for that in your core class. This method should take 1 parameter:

 * **object** (Any NewgroundsIO.models.* object)

### sendRequest

Sends an execute object with one or more components to the server.  Call this from executeComponent and executeQueue to handle the actual network transaction.  Should have the following parameters:

 * **execute** (NewgroundsIO.models.objects.Execute) - The prepared execute object containing one or more component objects.
 * **isRedirect** (boolean) - If true, this request should be launched in a new browser tab and will redirect to a proper web URL. 

Component models should all have an _isRedirect_ property indicating the component is designed as a redirect, and a _redirect_ property that can be set to false to override the default behavior.

You may want to include additional parameters for passing through callback references depending on how your environment handles object scoping.

### processResult

Processes the result object(s) returned by the server, building the appropriate models from the JSON response. This should take 1 parameter:

 * **result** (object) - A simple object containing component results.

This should return the NewgroundsIO.models.results.* object matching the component that was called.

This is a good place to hook into an objectFactory so you can easily create result objects using their component string.

This is also a good place to store values from specific components into any appropriate public properties.  For example, if the result was from _App.checkSession_, you could save the result object's session value to the core's session property.

## Next

[Let's look at what should be in our baseObject class](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/baseObject-(NewgroundsIO.models.baseObject))