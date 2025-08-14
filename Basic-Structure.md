For this developer's guide, we'll be using this basic structure for our library design.  By sticking as close to this guide as possible, you will help make it easier for developers to learn your library when coming from other libraries designed in these same patterns.

## Namespacing

To avoid naming conflicts, and for general organization, we recommend using namespaces or prefixes for you classes.  In this guide we'll be using an ECMAScript-style dot syntax, and using a top level **NewgroundsIO** namespace.

We'll put all of our models under **NewgroundsIO.models**, and our more specific object, component and results models in **NewgroundsIO.models.objects**, **NewgroundsIO.models.components**, **NewgroundsIO.models.results** respectively.

Object models will all share the same namespace, while components and results will have an additional level for their overall component.

For example, the namespace for a user object would be **NewgroundsIO.models.objects**, with its full path being **NewgroundsIO.models.objects.user**

The _Medal.unlock_ component's namespace will be **NewgroundsIO.models.components.Medal**, with its full path being, **NewgroundsIO.models.components.Medal.unlock**

And the result object for that component would have a namespace of **NewgroundsIO.models.results.Medal**, with its full path being, **NewgroundsIO.models.results.Medal.unlock**

Use whatever best practices are recommended for namespacing in your chosen environment.

## Wrapper Class

This class will likely be a static/singleton class with simple methods for storing your active **Core Object**, calling components and accessing loaded objects.  In this design, this will be the only class that's not namespaced, and we will simply call it **NGIO** so it can be accessed using simple calls like **NGIO.unlockMedal(medal_id)**.

## Core Object

This object will handle all your encoding and communication calls, and dispatching of results. All the magic happens here. You could put all of this functionality in your wrapper class, but this creates the possibility to have multiple instances set up for cases where you need to access to multiple projects from a single game.

## Models

Every component, result and data object used by NGIO should have a model object that can be used to validate properties.

Object models contain values for things like users, medals, scores, etc.
Component models contain all the values needed to execute a component on the server.
Result models contain all the values a component will return, and may include Object models.

## Base Models

We will have base classes that our model classes will extend from.  These will contain any methods and properties every model shares.  This can be simple things like a _required_ property, or more advanced things like a method for converting the model to a JSON string, or flat object your overall JSON parser can encode.

In this design, we'll have a **BaseObject** class that EVERY model extends from. This will have 2 child classes: **BaseComponent** and **BaseResult**, which will extend into our component and result models.

## Object Factory

Depending on your environment, you may want to make an object factory that can create model instances from flat object data. This is especially handy for generating result models from the string data the server returns.

## Dependencies

Depending on your environment, you may need some dependencies for your encryption and JSON encoding/decoding.  In this design doc, we'll assume you are using a language that supports JSON and Base64 encoding, or will be providing open-source libraries for those along with an encryption library capable of encrypting to 128-bit AES or RC4.