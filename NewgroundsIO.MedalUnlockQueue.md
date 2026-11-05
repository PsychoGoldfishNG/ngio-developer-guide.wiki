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
- **An unlock belongs to the player who earned it** - On a shared device, one player's unconfirmed unlock is never sent for another player.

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

## Public Properties
These are properties other scripts can read and set.

### keepGuestUnlocks
- **Description**: Whether an unlock attempted while nobody is signed in is kept and sent once a player signs in. When false, such an unlock is never recorded, and any guest entry already in the buffer is dropped on the next retry pass instead of being sent.
- **Type**: Boolean
- **Default Value**: true
- **Notes**: [NGIO](NGIO) exposes this as `keepGuestMedalUnlocks`. See [Whose unlock is it](#whose-unlock-is-it).

### holdGuestUnlocks
- **Description**: Whether guest entries wait for the game to claim or discard them, instead of going to whoever signs in next. With it on, a game can ask a player whether the medals earned while signed out are theirs, then call `claimGuestUnlocks()` or `discardGuestUnlocks()` with the answer.
- **Type**: Boolean
- **Default Value**: false
- **Notes**: Has no effect while `keepGuestUnlocks` is false, since no guest entry is kept then. [NGIO](NGIO) exposes this as `holdGuestMedalUnlocks`.

---

## Private Properties
These are properties only used internally by this object.

### storageKey
- **Description**: A unique key used to avoid naming collisions when saving the pending list. Built from the App ID, for the same reason [AppState](NewgroundsIO.AppState) `sessionStorageKey` is.
- **Type**: String

### inFlight
- **Description**: The ids currently out on a live request, whether it came from a fresh unlock or a retry pass. This is what lets a background pass skip anything already being sent instead of firing a duplicate request for the same id. In memory only, since it describes right now rather than something that has to survive a reload.
- **Type**: A set or list of numbers
- **Default Value**: Empty

### retryListeners
- **Description**: Everything that asked to hear about retry passes, each as a listener and the `thisArg` to call it with. Retries run on a timer with nobody waiting on a callback, so without this a game has no way to learn that a medal earned while the connection was down has now unlocked.
- **Type**: A list
- **Default Value**: Empty

---

## Public API
These are methods other scripts can access.

### getPendingIds()

#### Purpose:
Lists the medal ids currently recorded as requested but not yet ruled on, for any player.

#### Returns:
An array or list of medal ids, without duplicates. Empty when nothing is pending.

#### Behavior:
- Read the pending entries (see [Reading the stored entries](#reading-the-stored-entries)).
- Return the id of each, with duplicates removed.

---

### getGuestIds()

#### Purpose:
Lists the medal ids recorded while nobody was signed in, and not yet sent or discarded.

#### Returns:
An array or list of medal ids, without duplicates. Empty when there are none.

#### Behavior:
- Read the pending entries.
- Return the id of each entry owned by nobody, with duplicates removed.

---

### claimGuestUnlocks(ids, callback, thisArg)

#### Purpose:
Hands guest entries to the signed-in player and sends them.

#### Parameters:
`ids`
- **Description**: The medal ids to claim. Ids with no guest entry are ignored.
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
- **Description**: The same shape `unlock()` reports, one entry per id that was sent.
- **Type**: An array or list
- **Required**

#### Behavior:
- Take the signed-in player's user id as `user`.
- Read the pending entries, and take as `claimed` the ids in `ids`, with duplicates removed, that have an entry owned by nobody.
- If `user` is null, or `claimed` is empty, invoke the callback with an empty list and stop.
- **Re-own the entries before sending.** Remove every guest entry for an id in `claimed`, add an entry for each of those ids owned by `user` (unless there already is one), and write the list back.
- Take the ids in `claimed` that aren't in `inFlight`. If none are left, invoke the callback with an empty list and stop.
- Send them on behalf of `user`, the same way `unlock()` does, passing the callback along.

**Notes**:
- Re-owning first is what makes a claim survive a dropped connection. A claimed medal that can't be sent yet is now the player's own entry, so the retry pass sends it later, hold or no hold.

---

### discardGuestUnlocks(ids)

#### Purpose:
Drops guest entries for these ids without sending them.

#### Parameters:
`ids`
- **Description**: The medal ids to drop.
- **Type**: An array or list of numbers
- **Required**

#### Returns:
Nothing.

#### Behavior:
- Read the pending entries.
- Remove every entry owned by nobody whose id is in `ids`.
- If anything was removed, write the list back.

**Notes**:
- A player's own entries are never touched, even for the same id.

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
- **Description**: One entry per id, each carrying the `id`, the unlocked `medal` (or null), an `error` (or null), and a `status` saying where the attempt left the medal (see [Outcome status](#outcome-status)). `error` is null exactly when `status` is `UNLOCKED`.
- **Type**: An array or list
- **Required**

#### Behavior:
- Remove duplicates from `ids`. If nothing is left, invoke the callback with an empty list and stop.
- Take the signed-in player's user id as `user`, or null if nobody is signed in.
- **Record every id as pending, owned by `user`, before sending anything.** Skip this only when `user` is null and `keepGuestUnlocks` is false.
- Send the ids on behalf of `user` (see below), passing the callback along.

**Sending ids on behalf of a player** (shared with `retryPending()`):
- For each id:
  - Add it to `inFlight`.
  - Send a `Medal.unlock` for that id through [Core](NewgroundsIO.Core) `callComponent()`.
  - When the response comes back, remove the id from `inFlight`, and work out whether the gateway ruled on it using the table below. If it did, drop every pending entry for that id owned by `user` **or by nobody**.
  - Work out the outcome's `status` (see [Outcome status](#outcome-status)), after any drop.
- Once every id has come back, invoke the callback, if there is one, with the collected outcomes.

**Notes**:
- **A fresh unlock always sends immediately.** Nothing here delays an unlock waiting for a retry pass. The background pass exists only to recover requests an earlier attempt never got confirmation for.
- **Send one request per medal, not one batch.** The gateway rules on each medal separately, and `Core`'s component queue is shared with the game, so a background pass must never drain it.

---

### retryPending(callback, thisArg)

#### Purpose:
Re-sends what is still pending for whoever is signed in now.

#### Parameters:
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
- **Description**: The same shape `unlock()` reports, one entry per id this pass sent. An empty list when nothing was waiting.
- **Type**: An array or list
- **Required**

#### Behavior:
- Read the pending entries.
- If `keepGuestUnlocks` is false and any entry is owned by nobody, remove those entries and write the rest back.
- Take the signed-in player's user id as `user`, or null if nobody is signed in.
- Take the ids of the entries owned by `user`, plus those owned by nobody unless `holdGuestUnlocks` is true, with duplicates removed, minus anything currently in `inFlight`.
- If anything above fails, treat it as nothing to send.
- If nothing is left, invoke the callback, if there is one, with an empty list, and stop.
- Send them on behalf of `user`, the same way `unlock()` does. Don't record them again; they're already pending.
- Once every id has come back, invoke the callback, if there is one, with the outcomes, then call every retry listener with them. Loop over a copy of `retryListeners`, so a listener that removes itself doesn't make the next one get skipped.

**Notes**:
- **This never throws and never reports a failure.** A pass that cannot reach the gateway is exactly the case it exists to tolerate, and one bad pass must not stop later ones from running. Outcomes still say what happened, each with its `status`.
- Retry listeners hear only about passes that sent something. A pass with nothing waiting isn't news.
- Safe to call by hand, for instance on an application-level "back online" event.

---

### addRetryListener(listener, thisArg)

#### Purpose:
Asks to hear about every retry pass that sends anything, whether the timer or the game started it.

#### Parameters:
`listener`
- **Signature**: `listener(outcomes)`, with the same `outcomes` as `retryPending()`'s callback
- **Type**: Function
- **Required**

`thisArg`
- **Description**: Context to invoke `listener` in
- **Optional**

#### Returns:
Nothing.

#### Behavior:
- If `retryListeners` already holds this listener with this `thisArg`, stop.
- Otherwise add them to `retryListeners`.

**Notes**:
- This is how a game hears that a medal earned while the connection was down has now unlocked: look for outcomes whose `status` is `UNLOCKED`, and refresh whatever shows the player's medals.
- [NGIO](NGIO) exposes this as `addMedalRetryListener()`.

---

### removeRetryListener(listener, thisArg)

#### Purpose:
Stops a listener added with `addRetryListener()`.

#### Parameters:
`listener`
- **Description**: The listener to remove
- **Type**: Function
- **Required**

`thisArg`
- **Description**: The `thisArg` it was added with
- **Optional**

#### Returns:
Nothing.

#### Behavior:
- Remove the entry in `retryListeners` with this listener and this `thisArg`, if there is one.

**Notes**:
- [NGIO](NGIO) exposes this as `removeMedalRetryListener()`.

---

## Outcome status

Every outcome carries a `status`: where the attempt left the medal. `error` alone can't say this,
because a non-null `error` covers three very different situations. The gateway refused the medal
for good, or the medal is still waiting and will be sent again, or it was never kept at all. Define
the values as constants named `MedalUnlockStatus`, in whatever form the language favors.

| Status | Value | Meaning |
|---|---|---|
| `UNLOCKED` | `"unlocked"` | The gateway unlocked it. |
| `REJECTED` | `"rejected"` | The gateway ruled on this medal and refused it, `202` above all. It's not retried. |
| `PENDING` | `"pending"` | Not ruled on yet, and still in the buffer, so a retry pass will send it again. |
| `HELD` | `"held"` | Earned while nobody was signed in, and kept until the game claims or discards it (`holdGuestUnlocks`). |
| `DROPPED` | `"dropped"` | Not ruled on, and not in the buffer either: a guest unlock with `keepGuestUnlocks` off. Nothing will send it again. |

`error` is null exactly when `status` is `UNLOCKED`.

Working it out, once any drop for this answer has happened:
- If the gateway ruled on the medal, it's `UNLOCKED` with no error, and `REJECTED` otherwise.
- Otherwise look for a pending entry with this id, owned by `user` **or by nobody**. A guest entry counts because a retry pass sends guest entries for whoever is signed in, and they stay guest entries until ruled on.
  - None found: `DROPPED`.
  - A guest entry, sent with nobody signed in, while `holdGuestUnlocks` is true: `HELD`.
  - Anything else: `PENDING`.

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
> outcome: a player who earns a medal as a guest and signs in later should still get it, unless
> the game has turned that off with `keepGuestUnlocks`.

> **Keep writing to the buffer before the send.** It might look as though a medal that fails
> against a healthy gateway should never have been buffered at all. Do not restructure it that
> way. Writing before the send is what makes a crash or a reload mid-request survivable, and it
> has to stay. Buffer, send, then drop once the gateway rules. An id that fails against a healthy
> gateway sits in the buffer for a few milliseconds, which costs nothing.

With this rule there is no retry cap, no attempt counter, and no maximum age, and none of them
are needed. Nothing can retry indefinitely except a genuine connectivity failure, which is
exactly what should.

---

## Whose unlock is it

The buffer lives in local storage, so on a shared device (a family PC, a school lab, an expo
kiosk) it outlives the player who filled it. If entries were plain ids, a medal player A earned
offline would be sent the next time anyone signed in, and player B would get A's medal. So every
entry records who earned it:

| `user` on the entry | Sent when | Settled by |
|---|---|---|
| A player's user id | That player is signed in | A ruling while that player is signed in |
| null (nobody was signed in) | Anyone is signed in | A ruling for whoever that is |

- **A player's entry waits for them.** Signing out doesn't drop it. If they sign in on this
  device again, the next retry pass sends it. Another player never sends it.
- **A guest entry goes to whoever signs in next**, which on a personal device is the same person.
  Once the gateway rules on it, the guest entry is settled along with that player's own entry for
  the same id, if there is one.
- **`keepGuestUnlocks` turns guest entries off.** Some games hand out their own reward to
  signed-out players and don't want a medal to follow later. With it false, a signed-out unlock is
  never recorded, and guest entries already in storage are dropped instead of sent. A signed-in
  player's entries are unaffected.
- **`holdGuestUnlocks` lets the game ask first.** On a shared device, the next person to sign in
  may not be the one who earned the medal. With it true, guest entries are never sent on their
  own. The game lists them with `getGuestIds()`, asks the player whether they're theirs (usually
  right after sign-in, leaving out any medal the player already has), and then calls
  `claimGuestUnlocks()` or `discardGuestUnlocks()`.

### Reading the stored entries

The stored value is a list of entries, each with an `id` (number) and a `user` (number or null).

- Read the stored value at `storageKey`. If there is nothing stored, there are no entries.
- Decode it. If it does not decode, or does not decode to a list, there are no entries.
  Unparseable stored data is treated as absent, not as an error.
- For each item in the list:
  - A bare number is an entry written before entries recorded their player. Read it as that id,
    owned by nobody. Treating it as a guest entry keeps it from being lost, and the worst case is
    the one this section exists to prevent, limited to whatever was already in storage.
  - An object with a numeric `id` is an entry. Use its `user` if it's a number, otherwise null.
  - Skip anything else.

Write the list back as entries, never as bare ids. Adding an entry that is already there (same id,
same owner) leaves the list unchanged.
