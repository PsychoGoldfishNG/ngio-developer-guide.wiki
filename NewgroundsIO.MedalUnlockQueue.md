# MedalUnlockQueue

## Namespace:
`NewgroundsIO`

## Overview

The **MedalUnlockQueue** keeps a durable record of medal unlocks that were requested but never
confirmed, and retries them in the background until the gateway rules on each one.

A medal unlock is a single request, and a request can go missing. The connection drops partway
through, the server is down, or the player closes the tab before the response comes back. In
every one of those cases the player has already earned the medal, and an in-memory queue cannot
help, because the thing that lost the request is usually the same thing that ended the page. So
ids are written to storage **before** the request goes out, and cleared only once the gateway has
actually ruled on them.

This document describes **what the class does and why**, not how it is written in any specific programming language.

It is intended for:
- Developers (including amateur and self-taught)
- Contributors working in different languages
- AI/LLM-based code generators
- Design and planning discussions
- Encouraging consistent design across different platforms

---

## Design Goals
- **No earned medal is silently lost** - A request that never reached the gateway is retried, for as long as it takes.
- **Nothing retries forever except a real connectivity failure** - Once the gateway has ruled on a medal, that answer is final, whether it was yes or no.
- **No duplicate requests** - A background pass never re-sends an id that is already out on a live request.
- **A failed pass is not an error** - Being unable to reach the gateway is the condition this exists to tolerate, not something the caller has to handle.

---

## Where it sits

[Core](NewgroundsIO.Core) creates one of these in its constructor, the same way it creates
[AppState](NewgroundsIO.AppState). That is what scopes the buffer correctly: the pending set
belongs to one App ID, and `Core` is the per-app instance, so a static singleton would be wrong
the moment two `Core` objects run for two different projects.

[NGIO](NGIO) owns the retry cadence and nothing else, exactly as it does for `keepAlive()`: it
holds the timer, and the work happens down here. See [NGIO](NGIO) `retryPendingMedalUnlocks()`.

It depends on the generated models, [Errors](NewgroundsIO.Errors), and `Core` itself, which it
uses to send each unlock.

Build order: step 7, alongside [Core](NewgroundsIO.Core), which constructs it. See
[Home: Recommended Build Order](Home#recommended-build-order).

---

## Private Properties
These are properties only used internally by this object.

### storageKey
- **Description**: A unique key used to avoid naming collisions when saving the pending id list. Built from the App ID, for the same reason [AppState](NewgroundsIO.AppState) `sessionStorageKey` is.
- **Type**: String

### inFlight
- **Description**: The ids currently out on a live request, whether it came from a fresh unlock or a retry pass. This is what lets a background pass skip anything already being sent instead of firing a duplicate request for the same id. In memory only, since it describes right now rather than something that has to survive a reload.
- **Type**: A set or list of numbers
- **Default Value**: Empty

---

## Public API
These are methods other scripts can access.

### getPendingIds()

#### Purpose:
Lists the medal ids currently recorded as requested but not yet ruled on.

#### Returns:
An array or list of medal ids. Empty when nothing is pending.

#### Behavior:
- Read the stored value at `storageKey`.
- If there is nothing stored, return an empty list.
- Decode it. If it does not decode, or does not decode to a list, return an empty list. Unparseable stored data is treated as absent, not as an error.
- Return only the entries that are numbers.

---

### unlock(ids, callback, thisArg)

#### Purpose:
Unlocks one or more medals, recording each id before it is sent.

#### Parameters:
`ids`
- **Description**: The medal ids to unlock.
- **Type**: An array or list of numbers
- **Required**

`callback`
- **Signature**: `callback(outcomes)`
- **Type**: Function
- **Optional**

`thisArg`
- **Description**: Context to invoke `callback` in
- **Optional**

#### Returns:
Nothing.

#### Callback Parameters:
`outcomes`
- **Description**: One entry per id, each carrying the `id`, the unlocked `medal` (or null), and an `error` (or null). `error` is the only reliable success signal.
- **Type**: An array or list
- **Required**

#### Behavior:
- Remove duplicates from `ids`. If nothing is left, invoke the callback with an empty list and stop.
- **Record every id as pending before sending anything.**
- For each id:
  - Add it to `inFlight`.
  - Send a `Medal.unlock` for that id through [Core](NewgroundsIO.Core) `callComponent()`.
  - When the response comes back, remove the id from `inFlight`, work out whether the gateway ruled on it using the table below, and drop it from the pending list if it did.
- Once every id has come back, invoke the callback with the collected outcomes.

**Notes**:
- **A fresh unlock always sends immediately.** Nothing here delays an unlock waiting for a retry pass. The background pass exists only to recover requests an earlier attempt never got confirmation for.
- **Send one request per medal, not one batch.** The gateway rules on each medal separately, and `Core`'s component queue is shared with the game, so a background pass must never drain it.

---

### retryPending()

#### Purpose:
Re-sends everything still in the pending list.

#### Returns:
Nothing.

#### Behavior:
- Take the pending ids, minus anything currently in `inFlight`.
- If nothing is left, stop.
- Send them the same way `unlock()` does.

**Notes**:
- **This never throws and never reports a failure.** A pass that cannot reach the gateway is exactly the case it exists to tolerate, and one bad pass must not stop later ones from running.
- Safe to call by hand, for instance on an application-level "back online" event.

---

## When an id is dropped from the buffer

The buffer exists to survive connectivity failures, and nothing else. So the question to ask of
every outcome is not "did this succeed?" but **"has the gateway ruled on this specific medal?"**
If it has, the medal's fate is settled and retrying cannot change it. Drop it, whether the answer
was yes or no.

| What came back | Ruled on? | Action |
|---|---|---|
| No response at all | No. Nothing reached the gateway, or nothing came back | **Keep** |
| A response, but `success` is not true, so no component ran | No. The envelope was rejected before this medal was considered | **Keep** |
| A per-medal result that succeeded | Yes | **Drop** |
| A per-medal result that failed on a session-class error: `102`, `104`, `110`, `111` | No. The call was blocked on identity before the medal was looked at | **Keep** |
| A per-medal result that failed on anything else, `202` (`INVALID_MEDAL_ID`) above all | Yes. The gateway looked at this medal and rejected it | **Drop** |

A medal id that no longer exists, or was mistyped, or was removed from the game lands in that
last row. It is dropped on the first response that reaches the gateway and never retries again.
Everything meaning the gateway is down or the network is gone is kept and retried for as long as
it takes.

> **The session-class row is not an exception to the rule.** `Medal.unlock` requires a login, so
> an unlock attempted while signed out is refused *locally* by
> [BaseComponent](NewgroundsIO.BaseComponent) `getPreflightError()` and never sent, with code
> `102` or `110`. That refusal is deliberately built to be indistinguishable from a server
> refusal, so you cannot tell where it came from. You do not need to. Discriminate on the error
> **class** instead, and the local refusal lands in the keep set for free, which is the right
> outcome: a player who earns a medal as a guest and signs in later should still get it.

> **Keep writing to the buffer before the send.** It might look as though a medal that fails
> against a healthy gateway should never have been buffered at all. Do not restructure it that
> way. Writing before the send is what makes a crash or a reload mid-request survivable, and it
> has to stay. Buffer, send, then drop once the gateway rules. An id that fails against a healthy
> gateway sits in the buffer for a few milliseconds, which costs nothing.

With this rule there is no retry cap, no attempt counter, and no maximum age, and none of them
are needed. Nothing can retry indefinitely except a genuine connectivity failure, which is
exactly what should.
