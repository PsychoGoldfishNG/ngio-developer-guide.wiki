# Welcome to the Newgrounds.io Developer Guide wiki!

The guide exists to help developers who wish to create new libraries for unsupported platforms, or replace existing libraries that have fallen behind with updates and support.

The ultimate goal is for the majority of **Newgrounds.io** libraries to use a similar structure, enabling users to easily swap between platforms without having to re-learn how to implement the various features. *(It also makes it easier to provide support without having to know a specific programming language.)*

This guide is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

## What This Guide Covers

This guide is about **library architecture and design patterns**: how to structure a Newgrounds.io library so it behaves like the other ones. It is not an API reference. For API-specific details like component parameters, response formats, and encryption algorithms, always refer to the [official Newgrounds.io documentation](https://www.newgrounds.io/help/).

---

# Getting Started

Before you begin, familiarize yourself with these core **Newgrounds.io** concepts from the official documentation:

## Essential Concepts

### Components
Server-side functions that handle all API operations (medals, scoreboards, cloud saves, etc.). Components are named with two parts: a scope (e.g., `Medal`) and a method (e.g., `unlock`), written as `Medal.unlock`.

**[View the complete component list](https://www.newgrounds.io/help/components/)**

### Communication & Request Objects
All API calls are POST requests sent to the Newgrounds.io gateway. Requests must be formatted as JSON and wrapped in a **Request** object containing your `app_id`, optional `session_id`, and the components to `execute`.

**[Learn about communicating with the server](https://www.newgrounds.io/help/communicating-with-the-server/)**

### Object Models
The API uses structured objects for data exchange including **Request**, **Response**, **Result**, **Session**, **User**, **Medal**, **ScoreBoard**, **SaveSlot**, and **Error** objects.

**[View all object model definitions](https://www.newgrounds.io/help/objects/)**

### Encryption
Encryption obfuscates components that modify user accounts (unlocking medals, posting scores, etc.) to prevent cheating. Newgrounds.io supports **AES-128** and **RC4** ciphers, with **Base64** or **Hex** encoding.

**Use AES-128 with Base64 unless your platform forces your hand.** AES-128 is the stronger cipher, and it comes built into just about every modern platform. RC4 is only there for the rare case where AES genuinely isn't available: no crypto library, and no dependency you're willing to take on for this one feature. ActionScript 2 is the one platform in our own set that really lands in that bucket.

If you're targeting JavaScript, TypeScript, or anything else web-facing, the choice is already made for you. RC4 isn't part of the WebCrypto spec (`crypto.subtle`), so no browser exposes it, and Node's OpenSSL 3 provider disables it as a legacy cipher. AES-128-CBC is available natively in both. Using RC4 on those platforms would mean bundling your own implementation of it.

Base64 is the default encoding, and Hex is the fallback. Base64 is more compact, and any platform that can run a cipher in the first place already has a Base64 encoder. This isn't purely a client-side decision, though: the server has to know which encoding your app uses so it can decode what you send it. Switching to Hex means updating that setting in your Newgrounds.io project, not just changing a line of your code.

That same project setting applies to the `encryptionKey` string on your API Tools page. The key is encoded binary, in whatever encoding the project is set to, so decode it as Base64 under the default, or as Hex if you've switched. Don't mix the two.

**[Learn about implementing encryption](https://www.newgrounds.io/help/encryption/)**

### Passport & Sessions
Session IDs link users to the API. The **Newgrounds Passport** system handles user authentication through browser windows, with support for "remember me" functionality that extends sessions from hours to 30 days. Session expirations get reset with every API request containing a valid session ID.

**[Learn about Passport authentication](https://www.newgrounds.io/help/passport/)**

### Host Domains and Host Sessions
All of the Event and Referral components log actions by the domain hosting an app.

On Newgrounds, specifically, the hosted URL will contain a pre-authenticated session ID in the query string (if the end user is logged in to the site).

You will need to be able to extract these values from any URL hosting your app on the web. If your game is hosted on Newgrounds, the URL will look something like this:

`https://uploads.ungrounded.net/alternate/xxxxxxxxxx/yyyyyyyy_alternate_zzzz_r1.zip/?ngio_session_id=123456789.aBcdEfG123456hiJKLMNoP09876&NewgroundsAPI_PublisherID=1&NewgroundsAPI_SandboxID=fffffffffff&NewgroundsAPI_SessionID=asdfjkl8675309woowooLALA6767&NewgroundsAPI_UserName=SomeUserName&NewgroundsAPI_UserID=123456&ng_username=SomeUserName`

The **Host Domain** in this URL is `uploads.ungrounded.net`.
The **Host Session** is the value following `ngio_session_id`, in this case `123456789.aBcdEfG123456hiJKLMNoP09876` 

### Asynchronous Design (Callbacks, Promises and Binding)

Network-based APIs require asynchronous design patterns. When you call a function, execution continues immediately while the function runs in the background and executes a callback when complete.

For example, calling `App.checkSession`, even with a pre-authenticated session ID, won't immediately populate user data. You need to wait for the server to respond before accessing that data.

**Callback Model**

Class designs in this guide use callbacks: pass a function as a parameter, and it executes when the asynchronous operation completes.

**Every method that takes a callback also takes a trailing context parameter**, named `thisArg` throughout this guide:

```
unlock(callback, thisArg)
```

It means: invoke the callback so that its `this` / `self` is `thisArg` (e.g. `callback.call(thisArg, ...)` in JavaScript).

The examples here use `thisArg` because a language like ActionScript 2 has no other way to carry scope into a callback... no closures, no `Function.prototype.bind`, nothing. If your language handles scope on its own with closures, arrow functions, or bound method references, there's no obligation to carry the parameter forward just to match the signatures shown here. Drop it, or leave it in as an optional trailing parameter for callers who still want it. Either is fine. It's documented so you recognize it when you see it in the examples, not because every port has to reproduce it.

The parameter goes on the **method**, never in the callback's own parameter list. Callback signatures are `(value, error)`, covered next.

**Callback shape**

Most callbacks receive `(value, error)`, with `error` null on success:

```
unlock(function(medal, error) { ... }, this)
```

Always check `error` first. Most methods hand back a value on both paths (`Medal.unlock` gives you the medal whether or not the server accepted it), so getting a non-null value back does **not** mean the call succeeded. `error` is the reliable signal.

A few methods intentionally use a different callback shape, like `(error)` on its own, or a single status object. Those are called out on their own pages, and you should follow them as documented.

**A worked example**

`Medal.unlock()` takes `(callback, thisArg)` and calls back with `(medal, error)`. Here a small UI class unlocks a medal and updates its own display once the server answers:

```js
function MedalToast(hud) {
    this.hud = hud;
    this.shown = [];
}

MedalToast.prototype.award = function (medal) {
    // Pass `this` as thisArg so onAwarded runs on this instance.
    medal.unlock(this.onAwarded, this);
};

MedalToast.prototype.onAwarded = function (medal, error) {
    if (error) {
        this.hud.log("Couldn't unlock " + medal.name + ": " + error.message);
        return;
    }
    // `this` is the MedalToast, because it was passed as thisArg.
    this.shown.push(medal.id);
    this.hud.popToast(medal.name + " unlocked!");
};
```

Call `medal.unlock(this.onAwarded)` without that second argument and `onAwarded` runs with no `this` at all, so `this.hud` throws. In a language with no closures and no `bind`, `thisArg` is the only way to get the instance back into the callback. That's the entire reason the parameter exists.

**Promises**

If your platform's standard async pattern is **Promises**, have the wrapper return one instead of taking `(callback, thisArg)`. The `thisArg` parameter disappears, since `async` methods and arrow functions close over `this` for free:

```js
class MedalToast {
    constructor(hud) {
        this.hud = hud;
        this.shown = [];
    }

    async award(medal) {
        try {
            await medal.unlock();          // resolves with the medal
            this.shown.push(medal.id);     // `this` via closure, no thisArg
            this.hud.popToast(`${medal.name} unlocked!`);
        } catch (error) {
            this.hud.log(`Couldn't unlock ${medal.name}: ${error.message}`);
        }
    }
}
```

Translating the callback contract to a Promise:

| Callback form | Promise form |
|---|---|
| `callback(value, null)` on success | `resolve(value)` |
| `callback(value, error)` on failure | `reject(error)` |
| trailing `thisArg` | drop it, closures carry scope |
| method returns nothing | method returns `Promise<value>` |

There's one decision you'll want to make up front. Several methods (`Medal.unlock()`, `ScoreBoard.postScore()`) hand back a value on the failure path too: the same medal instance, with `unlocked` still `false`. A Promise only carries one of those, so pick a rule and apply it everywhere:

- **Reject on error (recommended).** This is the idiomatic choice, and it keeps `try/catch` readable. If a caller needs the partial value from a failed call, attach it to the rejection: `const e = new Error(error.message); e.medal = medal; reject(e);`
- **Always resolve with `{ value, error }`.** You keep both, but now every caller has to branch on `error` by hand, which is the exact chore Promises exist to remove. Only do this if you have a specific reason.

Whichever you choose, make every method in the library follow it, so callers only have to learn the rule once.

---

## Library Architecture

This guide follows a recommended structure, so implementations stay consistent and developers can move between platforms without relearning everything.

### Namespacing
Use namespaces or prefixes to avoid naming conflicts. This guide uses dot syntax with a top-level `NewgroundsIO` namespace:

- **NewgroundsIO.models.objects** - Data objects (User, Medal, Session, etc.)
- **NewgroundsIO.models.components** - Component definitions organized by scope (e.g., `NewgroundsIO.models.components.Medal.unlock`)
- **NewgroundsIO.models.results** - Result objects matching component structure (e.g., `NewgroundsIO.models.results.Medal.unlockResult`)

**The `Result` suffix on result classes is required**, because a component and its result would otherwise be the same symbol in the same scope. The suffix applies to the class and file name only. The model still reports its `objectName` as the bare component path, `"Medal.unlock"`, which is what result dispatch matches on:

| | value |
|---|---|
| class / file name | `unlockResult` |
| namespace | `NewgroundsIO.models.results.Medal` |
| `objectName` | `"Medal.unlock"`, **no** suffix |
| `objectType` | `"result"` |

### Core Classes

**NGIO (Wrapper Class)**
- Simplified API for common operations
- Static/singleton pattern for easy access (e.g., `NGIO.unlockMedal(id)`)
- Manages session state and loaded data
- Only non-namespaced class for developer convenience

**Core Object**
- Handles encoding, encryption, and network communication
- Provides public `encryptData()` method for component encryption and testing
- Dispatches and processes server responses
- Supports multiple instances for accessing multiple projects
- Lives at `NewgroundsIO.Core`

**AppState**
- Stores current application state loaded from the server
- Maintains synchronized copies of medals, scoreboards, save slots, session data, etc.
- Uses observer patterns (via `importFromObject()`) to keep data up-to-date without replacing object references
- Lives at `NewgroundsIO.AppState`

**MedalUnlockQueue**
- Keeps a durable record of medal unlocks that were requested but never confirmed, and retries them in the background.
- Records each id before its request goes out, so an unlock survives a dropped connection or a tab closed mid-request.
- Clears an id once the gateway has ruled on it, whether the answer was yes or no, so only a genuine connectivity failure retries.
- Lives at `NewgroundsIO.MedalUnlockQueue`

**SessionStatus**
- Helper class for simplifying the status of a client session.
- Provides a consistent response model for the `NGIO.checkSession()` method.
- Compares values in a **Session** model with values from the **NGIO** wrapper to provide simple status codes.
- Lives at `NewgroundsIO.SessionStatus`

**Errors**
- Helper class for generating **Error** models with proper codes and messages.
- Provides a list of constant error codes and a map of related error messages.
- Can automatically assign a message based on known error codes.
- Lives at `NewgroundsIO.Errors`

**HttpRequestHelper**
- Serialization helper that builds the plain gateway request object from a **Request** model, encrypting any secure components at send time.
- Keeps wire-format and encryption logic out of the `Request` and `Execute` models, so neither one needs a serialization override.
- Lives at `NewgroundsIO.HttpRequestHelper`

**HttpResponseHelper**
- Serialization helper that turns a decoded gateway reply into a populated **Response**: its own fields, one typed result model per component, and an `AppState` sync.
- It's a four-step job, and the steps have to happen in a specific order, which is more than an `importFromObject()` override can express. That's why it lives outside the model.
- Lives at `NewgroundsIO.HttpResponseHelper`


### Models
Every component, result, and data object should have a model class:

- **Object Models** - Represents API data (Users, Medals, ScoreBoards, Sessions, etc) and data wrappers (Responses, Executes, Requests, etc).
- **Component Models** - Define and validate parameters needed to execute server components.
- **Result Models** - Define data structures returned from components.

**Base Models:**
- `NewgroundsIO.BaseObject` - Parent class for all models with type validation (`getFullObjectName()`), observer patterns (`importFromObject()`), and serialization methods
- `NewgroundsIO.BaseComponent` - Extended by component models, handles session validation
- `NewgroundsIO.BaseResult` - Extended by result models, provides consistent response structure with `success` and `error` properties

Base models will contain all shared properties and methods. You will need to extend these for every API object, data wrapper, component and component result to fill in their individual properties.

Some models will also require additional methods relating to actions that can be executed with them. For example, **Medal** objects should have an `unlock()` method that wraps executing the `Medal.unlock` component with parameters matching the source **Medal**. See the [Model Generation](Model-Generation) guide for more information.

### Supporting Features

**Model Generation**
- Official JSON schema available at [https://www.newgrounds.io/help/objects_and_components.json](https://www.newgrounds.io/help/objects_and_components.json)
- Defines structure for all object, component, and result models
- [NodeJS generator tool available](https://github.com/PsychoGoldfishNG/ngio-object-model-generator) for automated model creation
- See the [Model Generation](Model-Generation) guide for details on implementing custom generators.

**Object Factory**
- Creates model instances from server response data
- Simplifies deserialization of JSON responses
- Not really optional: `Core` looks up types by a string it only has at runtime (the `"Medal"` in `castToExpectedType`, or the `"Medal.unlock"` in a component call), and the factory is what turns that string into an instance. Skip it and you're hand-maintaining lookup tables scattered across every model. See [Model Generation](Model-Generation).

**Dependencies**
Your environment needs to support (or you'll need to provide libraries for):
- HTTPS network requests, either using Form Data via POST, or using the JavaScript Fetch API
- JSON encoding/decoding
- AES-128 or RC4 encryption. Prefer AES-128, and fall back to RC4 only if AES is genuinely unreachable on your platform. On anything web-facing, only AES-128 is reachable through native crypto (`crypto.subtle`/`node:crypto`); RC4 would need a bundled implementation.
- Base64 or Hexadecimal encoding. Prefer Base64 (see Encryption above). Hex is a fallback that requires a matching project-level setting.

---

## Building a Library

We have provided guides for how each class should be structured and function. These are written in plain English, which you will need to translate into your chosen language.

In the [NodeJS generator tool](https://github.com/PsychoGoldfishNG/ngio-object-model-generator), there are scripts to generate pseudo-code files that mirror these guides, as well as pseudo-code templates for automatically building all of the **Object**, **Component** and **Result** models.

Whenever possible, class files should be saved in paths matching their namespace. For example, if this was a JavaScript project, and all of my classes were going to be in a `newgrounds-io-js` directory, my file structure would look something like:

```
./newgrounds-io-js/NGIO.js
./newgrounds-io-js/NewgroundsIO/Core.js
./newgrounds-io-js/NewgroundsIO/AppState.js
./newgrounds-io-js/NewgroundsIO/SessionStatus.js
./newgrounds-io-js/NewgroundsIO/Errors.js
./newgrounds-io-js/NewgroundsIO/HttpRequestHelper.js
./newgrounds-io-js/NewgroundsIO/HttpResponseHelper.js
./newgrounds-io-js/NewgroundsIO/BaseObject.js
./newgrounds-io-js/NewgroundsIO/BaseComponent.js
./newgrounds-io-js/NewgroundsIO/BaseResult.js
./newgrounds-io-js/NewgroundsIO/models/objects/Medal.js
./newgrounds-io-js/NewgroundsIO/models/components/Medal/unlock.js
./newgrounds-io-js/NewgroundsIO/models/results/Medal/unlockResult.js
... etc ...
```

Note where the base classes sit: **directly under `NewgroundsIO/`, not inside `models/`.**

That split is a working rule, not a filing preference. Everything under `models/` is generated
output. The generator owns that directory outright, and it needs to be able to delete and rebuild
the whole thing without destroying any hand-written work. Put a base class in there and you've
lost that, because now the directory holds files you can never afford to lose. Anything
hand-written lives above `models/`.

Note also that the result file is `unlockResult.js`, not `unlock.js`. Result classes take a
`Result` suffix so they don't collide with the component of the same name. The suffix is on the
class and file name only; the model still reports its `objectName` as the bare component path,
`"Medal.unlock"`. See [Model Generation](Model-Generation).

Always aim to use the best practices for your target platform, but do your best to stick to the spirit of these conventions.

### Recommended Build Order

The class guides below are listed by role, with **Core** first because it's the hub everything
else talks to. That's a reading order, not a build order. Start with **Core** and you'll stall
immediately: nearly every one of its methods reaches for `ObjectFactory` and the generated models
to build `Request`/`Response`/`Execute` objects and dispatch results, and none of that exists yet.
Build from the bottom up instead:

1. **Errors** - No dependencies. Every other class below calls into it for error codes and messages.
2. **BaseObject** - The foundation every model extends. Depends only on Errors.
3. **BaseComponent** and **BaseResult** - Both extend BaseObject and use Errors for session and
   validation failures. The order between these two doesn't matter.
4. **Generated models** (`models/objects`, `models/components`, `models/results`) and
   **ObjectFactory** - Run the [model generator](Model-Generation) against the schema once the
   base classes exist, and it produces all of these together. If you're translating by hand
   instead, write ObjectFactory first, as three lookup switches over the schema. The alternative
   is scattering direct constructor calls through fifty model files.
5. **SessionStatus** - A small, standalone helper, but its `user` and `error` properties are typed
   against the generated `User` and `Error` models, so it needs step 4 done first.
6. **HttpRequestHelper** and **HttpResponseHelper** - The serialization helpers. They need the
   generated `Request`/`Execute`/`Response` models, the object factory, and Errors. The response
   helper also touches AppState. Both of these reference Core and are referenced by it (they need
   Core for encryption, Core needs them to send and receive), so build them alongside Core rather
   than strictly before it.
7. **Core** and **MedalUnlockQueue** - Core depends on ObjectFactory, the generated models, and the
   serialization helpers for nearly everything. Its constructor also creates an `AppState`, so those
   two reference each other as well. Most languages handle that fine with a forward declaration or
   an interface, but don't expect a clean one-then-the-other split between them. The queue needs the
   generated models, Errors, and Core, and Core's constructor creates it, so build it here rather
   than giving it a step of its own.
8. **AppState** - Depends on Core, ObjectFactory, Errors, and SessionStatus. It also owns the
   private local save-slot store backing the save slot local fallback, described on its own page.
9. **NGIO** - The top-level wrapper, and the only class that touches all of the above. Write it last.

### Class Guides:

- **[NewgroundsIO.Core](NewgroundsIO.Core)**
- **[NewgroundsIO.Errors](NewgroundsIO.Errors)**
- **[NewgroundsIO.AppState](NewgroundsIO.AppState)**
- **[NewgroundsIO.MedalUnlockQueue](NewgroundsIO.MedalUnlockQueue)**
- **[NewgroundsIO.SessionStatus](NewgroundsIO.SessionStatus)**
- **[NewgroundsIO.HttpRequestHelper](NewgroundsIO.HttpRequestHelper)**
- **[NewgroundsIO.HttpResponseHelper](NewgroundsIO.HttpResponseHelper)**
- **[NewgroundsIO.BaseObject](NewgroundsIO.BaseObject)**
- **[NewgroundsIO.BaseComponent](NewgroundsIO.BaseComponent)**
- **[NewgroundsIO.BaseResult](NewgroundsIO.BaseResult)**
- **[NGIO](NGIO)**

For information about generating individual **Object**, **Component** and **Result** models, see [Model Generation](Model-Generation)

### Design Guides

- **[Component Design Guide](Component-Design-Guide)** - Visual guidance, colors, fonts, and assets for building medal popups, scoreboards, save managers, and other UI prefabs in the Classic and Modern styles.
