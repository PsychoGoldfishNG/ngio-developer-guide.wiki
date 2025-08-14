For this developer's guide, we'll be using this basic structure for our library design.

## Wrapper Class

This class will likely be a static/singleton class with simple methods for storing your active **Core Object**, calling components and accessing loaded objects.

## Core Object

This object will handle all your encoding and communication calls, and dispatching of results. All the magic happens here.

## Base Objects

We will have base objects that any model objects extend from.  These will contain any methods and properties every model shares.  This can be simple things like a _required_ property, or more advanced things like a method for converting the model to a JSON string, or flat object your overall JSON parser can encode.

In this design, we'll have a **BaseObject** class that EVERY model extends from, and **BaseComponent** and **BaseResult** that extend that for our component and result models.

## Models

Every component, result and data object used by NGIO should have a model object that can be used to validate properties.  In this design, we'll use namespaces to differentiate the model types.  We'll be using an ECMAScript-style dot syntax in this guide, and prefix everything with a top level **NewgroundsIO** namespace.

For example, the namespace for the _Medal.unlock_ component model will be **NewgroundsIO.models.components.Medal** and the model object will be **unlock**.  The full path being, **NewgroundsIO.models.components.Medal.unlock**

Use whatever best practices are recommended for namespacing in your chosen environment.

## Object Factory

Depending on your environment, you may want to make an object factory that can create model instances from flat object data.

## Dependencies

Depending on your environment, you may need some dependencies for your encryption and JSON encoding/decoding.