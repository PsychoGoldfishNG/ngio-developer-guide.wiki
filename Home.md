# Welcome to the Newgrounds.io Developer Guide wiki!

The guide exists to help developers who wish to create new libraries for unsupported platforms, or replace existing libraries that have fallen behind with updates and support.

The ultimate goal is for the majority of **Newgrounds.io** libraries to use a similar structure, enabling users to easily swap between platforms without having to re-learn how to implement the various features. *(It also makes it easier to provide support without having to know a specific programming language.)*

This guide is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

## Implementation Goals

This guide focuses on **library architecture and design patterns** for implementing Newgrounds.io across different platforms. For API-specific details (component parameters, response formats, encryption algorithms), always refer to the official documentation linked above.

---

# Getting Started

Before you begin, familiarize yourself with these core **Newgrounds.io** concepts from the official documentation:

## Essential Concepts

### Components
Server-side functions that handle all API operations (medals, scoreboards, cloud saves, etc.). Components are named with two parts: a scope (e.g., `Medal`) and a method (e.g., `unlock`), written as `Medal.unlock`.

**[→ View the complete component list](https://www.newgrounds.io/help/components/)**

### Communication & Request Objects
All API calls are POST requests sent to the Newgrounds.io gateway. Requests must be formatted as JSON and wrapped in a **Request** object containing your `app_id`, optional `session_id`, and the components to `execute`.

**[→ Learn about communicating with the server](https://www.newgrounds.io/help/communicating-with-the-server/)**

### Object Models
The API uses structured objects for data exchange including **Request**, **Response**, **Result**, **Session**, **User**, **Medal**, **ScoreBoard**, **SaveSlot**, and **Error** objects.

**[→ View all object model definitions](https://www.newgrounds.io/help/objects/)**

### Encryption
Encryption obfuscates components that modify user accounts (unlocking medals, posting scores, etc.) to prevent cheating. Newgrounds.io supports **AES-128** and **RC4** ciphers with **Base64** or **Hex** encoding.

**Prefer AES-128 with Base64.** It's the stronger cipher, it's natively available on virtually every modern platform (see the JS/TS note below), and it's what new libraries should default to. RC4 is supported only as a fallback for platforms where AES is genuinely unreachable — no crypto library, no acceptable dependency footprint for this one feature — not as an equally-good alternative to reach for by default. (AS2, the oldest reference implementation, is the one library that actually needs it — it has no usable AES option.) The obfuscation is there to raise the cost of casual tampering, not to protect secrets; the server validates everything regardless.

**Platform note for JS/TS/web-facing ports specifically:** RC4 is not part of the WebCrypto spec (`crypto.subtle`) — no browser exposes it — and Node's default OpenSSL 3 provider disables it as a legacy cipher, so `node:crypto` can't reach it either. AES-128-CBC, by contrast, is natively available everywhere via `crypto.subtle`/`node:crypto`'s WebCrypto surface. A web-facing port that wants RC4 anyway has to bundle its own stream-cipher implementation rather than reaching a platform API for it — another reason AES should be the default here, not just the fallback-of-last-resort case.

**Prefer Base64 encoding of the encrypted bytes; Hex is a configurable fallback.** Base64 is the standard — more compact, and every platform capable of running a cipher in the first place already has a Base64 encoder. Encoding isn't purely a client-side choice, though: the server has to know which one your app is using to decode what it receives, so switching to Hex means updating that app's encoding setting in your Newgrounds.io project, not just changing a line of client code. Reach for Hex only if your platform genuinely can't produce/consume Base64 cleanly; otherwise, stick with the default.

The `encryptionKey` string from your project's API Tools page is itself encoded binary, in whatever encoding that project is set to. Under the Base64 default, decode the key as Base64 before use. If you've switched the project to Hex, the key you're given is Hex-encoded too — decode it as Hex, not Base64. The two settings move together: don't mix a Base64 key with Hex ciphertext encoding or vice versa.

**[→ Learn about implementing encryption](https://www.newgrounds.io/help/encryption/)**

### Passport & Sessions
Session IDs link users to the API. The **Newgrounds Passport** system handles user authentication through browser windows, with support for "remember me" functionality that extends sessions from hours to 30 days. Session expirations get reset with every API request containing a valid session ID.

**[→ Learn about Passport authentication](https://www.newgrounds.io/help/passport/)**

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

**This guide's examples use `thisArg` because that's what the oldest reference implementation (AS2, which has no `Function.prototype.bind`) needed to carry scope into a callback.** If your target language has proper scoping — closures, arrow functions, bound method references — and you don't need `thisArg`, there's no obligation to carry the parameter forward just to match the signature shown here. Drop it, or keep it as an optional trailing parameter for callers who still want it; either is fine. The point of documenting the convention is so you recognize it when you see it in the guide's examples, not so every port is bound to reproduce it.

It goes on the **method**, never in the callback's own parameter list. Callback signatures are `(value, error)` — see below.

**Callback shape**

Most callbacks receive `(value, error)`, with `error` null on success:

```
unlock(function(medal, error) { ... }, this)
```

Check `error` first when it is present. Most methods hand back a value on both paths — `Medal.unlock` returns the medal whether or not the server accepted it — so the value being non-null is **not** a success signal. `error` is the reliable one on those methods.

A few methods intentionally use different callback shapes (for example `(error)`-only or a single status object). Those are called out on their own pages and should be followed as documented.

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

Call `medal.unlock(this.onAwarded)` without the second argument and `onAwarded` runs with no `this` — `this.hud` throws. In a language with no closures and no `bind` (AS2, the oldest reference implementation), `thisArg` is the only way to get the instance back into the callback. That is the entire reason the parameter exists.

**Promises**

If your platform's standard async pattern is **Promises**, have the wrapper return one instead of taking `(callback, thisArg)`. The `thisArg` parameter disappears — `async` methods and arrow functions close over `this` for free:

```js
class MedalToast {
    constructor(hud) {
        this.hud = hud;
        this.shown = [];
    }

    async award(medal) {
        try {
            await medal.unlock();          // resolves with the medal
            this.shown.push(medal.id);     // `this` via closure — no thisArg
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
| trailing `thisArg` | drop it — closures carry scope |
| method returns nothing | method returns `Promise<value>` |

One wrinkle to decide deliberately: several methods (`Medal.unlock()`, `ScoreBoard.postScore()`) hand back a **value on the failure path too** — the same medal instance, with `unlocked` still `false`. A Promise port has to pick one rule and apply it everywhere:

- **Reject on error (recommended).** Idiomatic, and `try/catch` stays readable. If a caller needs the partial value from a failed call, attach it to the rejection — `const e = new Error(error.message); e.medal = medal; reject(e);`
- **Always resolve with `{ value, error }`.** Keeps both, but now every caller branches on `error` by hand — the exact ergonomic cost Promises exist to remove. Only do this if you have a specific reason.

Whichever you choose, make every method in the library follow it, so callers learn the rule once.

---

## Library Architecture

This guide follows a recommended structure to ensure consistency across implementations, making it easier for developers to transition between platforms.

### Namespacing
Use namespaces or prefixes to avoid naming conflicts. This guide uses dot syntax with a top-level `NewgroundsIO` namespace:

- **NewgroundsIO.models.objects** - Data objects (User, Medal, Session, etc.)
- **NewgroundsIO.models.components** - Component definitions organized by scope (e.g., `NewgroundsIO.models.components.Medal.unlock`)
- **NewgroundsIO.models.results** - Result objects matching component structure (e.g., `NewgroundsIO.models.results.Medal.unlockResult`)

**The `Result` suffix on result classes is required**, because the component and its result would otherwise be the same symbol in the same scope. The suffix applies to the class and file name only — the model still reports its `objectName` as the bare component path, `"Medal.unlock"`, which is what result dispatch matches on:

| | value |
|---|---|
| class / file name | `unlockResult` |
| namespace | `NewgroundsIO.models.results.Medal` |
| `objectName` | `"Medal.unlock"` — **no** suffix |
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
- Keeps wire-format and encryption logic out of the `Request` and `Execute` models — neither carries a serialization override.
- Lives at `NewgroundsIO.HttpRequestHelper`

**HttpResponseHelper**
- Serialization helper that turns a decoded gateway reply into a populated **Response** — its own fields, one typed result model per component, and an `AppState` sync.
- A four-step job with a load-bearing order that can't be expressed as an `importFromObject()` override, which is why it lives outside the model.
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

Some models will also require additional methods relating to actions that can be executed with them. For example, **Medal** objects should have an `unlock()` method that wraps executing the `Medal.unlock` component with parameters matching the source **Medal**. See the [Model Generation](Model-Generation.md) guide for more information.

### Supporting Features

**Model Generation**
- Official JSON schema available at [https://www.newgrounds.io/help/objects_and_components.json](https://www.newgrounds.io/help/objects_and_components.json)
- Defines structure for all object, component, and result models
- [NodeJS generator tool available](https://github.com/PsychoGoldfishNG/ngio-object-model-generator) for automated model creation
- See the [Model Generation](Model-Generation.md) guide for details on implementing custom generators.

**Object Factory**
- Creates model instances from server response data
- Simplifies deserialization of JSON responses
- Not optional in practice: `Core` looks up types by a runtime string (e.g. the `"Medal"` in `castToExpectedType`, or `"Medal.unlock"` in a component call), and the factory is the only thing that turns that string into an instance without hand-maintained lookup tables scattered across every model. See [Model Generation](Model-Generation.md).

**Dependencies**
Ensure your environment supports or provide libraries for:
- HTTPS network requests, either using Form Data via POST, or using the JavaScript Fetch API
- JSON encoding/decoding
- AES-128 or RC4 encryption — prefer AES-128; fall back to RC4 only if AES is genuinely unreachable on your platform. On a JS/TS/web-facing platform, only AES-128 is reachable via native crypto (`crypto.subtle`/`node:crypto`) — RC4 needs a bundled implementation, since it's absent from WebCrypto and disabled by default in modern OpenSSL.
- Base64 or Hexadecimal encoding — prefer Base64 (see Encryption above); Hex is a fallback that requires a matching project-level setting

---

## Building a Library

We have provided guides for how each class should be structured and function. These are written in plain English, which you will need to translate into your chosen language.

In the [NodeJS generator tool](https://github.com/PsychoGoldfishNG/ngio-object-model-generator), there are scripts to generate psuedo-code files that mirror these guides, as well as psuedo-code templates for automatically building all of the **Object**, **Component** and **Result** models.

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

That split is a working rule, not a taxonomy preference. Everything under `models/`
is generated output — the generator owns that directory outright and can delete and
rebuild it without destroying hand-written work. Put a base class in there and that
guarantee is gone, because now the directory holds some files you must never lose.
Anything hand-written lives above `models/`.

Note also that the result file is `unlockResult.js`, not `unlock.js` — result classes
take a `Result` suffix so they don't collide with the component of the same name. The
suffix is on the class and file name only; the model still reports its `objectName` as
the bare component path, `"Medal.unlock"`. See [Model Generation](Model-Generation.md).

Always aim to use the best practices for your target platform, but do your best to stick to the spirit of these conventions.

### Recommended Build Order

The class guides below are ordered by role — **Core** is the hub, so it reads first — not by
build order. Implementing them in that order is a dead end: **Core** reaches for `ObjectFactory`
and the generated models on nearly every method (building `Request`/`Response`/`Execute`,
dispatching results), none of which exist yet if you start there. Build bottom-up instead:

1. **Errors** — no dependencies. Every other class below calls into it for error codes and messages.
2. **BaseObject** — the foundation every model extends; depends only on Errors.
3. **BaseComponent** and **BaseResult** — extend BaseObject and use Errors for session/validation
   failures. Order between these two doesn't matter.
4. **Generated models** (`models/objects`, `models/components`, `models/results`) and
   **ObjectFactory** — run the [model generator](Model-Generation.md) against the schema once the
   base classes exist; it produces these together. Translating by hand instead? Write ObjectFactory
   first, as three lookup switches over the schema, rather than scattering direct constructor calls
   through fifty model files.
5. **SessionStatus** — a small, standalone helper, but its `user` and `error` properties are typed
   against the generated `User` and `Error` models, so it needs step 4 done first.
6. **HttpRequestHelper** and **HttpResponseHelper** — the serialization helpers. They need the
   generated `Request`/`Execute`/`Response` models, the object factory, and Errors. The response
   helper also touches AppState, and both are mutually referential with Core (they need Core for
   encryption; Core needs them to send and receive), so build them alongside Core rather than
   strictly before it.
7. **Core** — depends on ObjectFactory, the generated models, and the serialization helpers for
   nearly everything. Its constructor also creates an `AppState`, so the two are mutually
   referential; most languages handle that fine via a forward declaration or interface, but don't
   expect a clean one-then-the-other split between them.
8. **AppState** — depends on Core, ObjectFactory, Errors, and SessionStatus.
9. **NGIO** — the top-level wrapper, and the only class that touches all of the above. Write it last.

### Class Guides:

- **[NewgroundsIO.Core](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.Core)**
- **[NewgroundsIO.Errors](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.Errors)**
- **[NewgroundsIO.AppState](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.AppState)**
- **[NewgroundsIO.SessionStatus](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.SessionStatus)**
- **[NewgroundsIO.HttpRequestHelper](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.HttpRequestHelper)**
- **[NewgroundsIO.HttpResponseHelper](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.HttpResponseHelper)**
- **[NewgroundsIO.BaseObject](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.BaseObject)**
- **[NewgroundsIO.BaseComponent](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.BaseComponent)**
- **[NewgroundsIO.BaseResult](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NewgroundsIO.BaseResult)**
- **[NGIO](https://github.com/PsychoGoldfishNG/ngio-developer-guide/wiki/NGIO)**

For information about generating individual **Object**, **Component** and **Result** models, see [Model Generation](Model-Generation.md)

### Design Guides

- **[Component Design Guide](Component-Design-Guide.md)** — visual guidance, colors, fonts, and assets for building medal popups, scoreboards, save managers, and other UI prefabs in the Classic and Modern styles.