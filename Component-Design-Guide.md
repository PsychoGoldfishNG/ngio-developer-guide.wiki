# Designing Prefabs & Components

This guide covers the *visual* side of building Newgrounds.io UI prefabs/components: medal popups, scoreboards, save managers, and similar on-screen elements.

**This is guidance, not a spec.** Every engine handles layout, tweening, and asset formats differently, so nothing here is meant to be followed pixel-for-pixel. Treat colors, sizes, and timings as a starting point, and use the provided assets to keep your own components feeling consistent with everyone else's.

## Two Visual Styles

There are two recognized visual styles for Newgrounds.io components:

| Style | Description |
|---|---|
| **Classic** | The look used by older Flash games, designed for the smaller screen resolutions common at the time. Kept for reference/nostalgia. |
| **Modern** | The current standard, inspired by the present-day newgrounds.com site design. **Recommended for new libraries.** |

If you do implement Classic-style components, keep in mind they were designed for small viewports and can be hard to read on modern displays; consider scaling them up rather than using their original pixel dimensions as-is.

## General Principles (both styles)

- **Fonts are linked, not bundled.** To avoid font-licensing/distribution issues, this guide links to the fonts used in the reference designs rather than shipping font files. Treat the named font as the *intent*; substituting a similar freely-licensed font is perfectly fine.
- **Animations assume 60fps.** Where a frame count is given below, it's relative to a 60fps timeline. If your engine ticks at a different rate, convert by duration (frames divided by 60) rather than by frame count.
- **Respect a global sound/volume setting.** If your component plays sound (e.g. medal unlock chimes), don't hard-code it to always play at full volume. Consider exposing something like a static `NGIO.soundEnabled` / `NGIO.volume` that the host game can set from its own options menu, and have every sound-playing component check it before playing. This keeps popup sounds from stepping on a game's own audio mix, or a muted player's expectations.
- **Expose a close/dismiss hook.** Any component with a close ("X") button should give host code a way to know when the user has dismissed it (a callback, event, or promise); don't just destroy it silently.
- **The provided assets are a starting point.** Recolor or restyle them to fit your own game's palette. What matters most for "feeling like Newgrounds" is the overall visual language, dark rounded panels with an orange accent, not the exact hex values.

---

## Classic Style

Reference images: [classic_medal_popup.png](img/classic_medal_popup.png), [classic_scoreboard.png](img/classic_scoreboard.png)
Background assets: [classic_background.png](assets/backgrounds/classic_background.png), [classic_medal_bg.png](assets/backgrounds/classic_medal_bg.png)

![Classic medal popup](img/classic_medal_popup.png) ![Classic scoreboard](img/classic_scoreboard.png)

Observed characteristics:
- Near-black background (`#141414` to `#262626` range), often with a subtle dark grunge/texture overlay (see [classic_background.png](assets/backgrounds/classic_background.png)).
- Amber/gold accent color (`~#EEB211`) used for usernames and highlighted text.
- The medal popup uses an amber corner-bracket frame around a dark portrait/icon area, rather than a full-bleed background.
- The "MEDAL GET!" text is a gray gradient baked directly into [classic_medal_bg.png](assets/backgrounds/classic_medal_bg.png): it isn't rendered as live text, so no font applies to it.
- The scoreboard's "High Scores" header is live white text.
- Layouts are compact: the sample scoreboard is only ~308px wide.

We haven't standardized a font pairing or unlock animation for Classic the way we have for Modern (below); these designs predate that level of specification. If you're reviving this style, favor readability: scale elements up for modern screen sizes, keep contrast high against the dark background, and feel free to reuse the Modern animation timeline in the [Modern Medal Unlock](#modern_medal_unlock) section if you want a unified motion.

---

## Modern Style

Reference images: [modern_medal_unlock.png](img/modern_medal_unlock.png), [modern_scoreboard_full.png](img/modern_scoreboard_full.png), [modern_scoreboard_single.png](img/modern_scoreboard_single.png), [modern_scoreboard_minimal.png](img/modern_scoreboard_minimal.png), [modern_save_manager.png](img/modern_save_manager.png), [modern_save_manager_supporter.png](img/modern_save_manager_supporter.png)

### Core Palette

| Hex | Typical use |
|---|---|
| `#FF430D` | Brand orange-red: high-impact moments (medal unlock background/glow) |
| `#FDA238` | Accent orange: active tabs/buttons, links, usernames, slot numbers, stat values |
| `#0F0B0C` | Primary panel background (near-black) |
| `#221F20` | Alternating row / secondary panel background |
| `#2C2527` | Save-slot (unselected) background |
| `#666666` | Selected/hover row background, scrollbar thumb |
| `#9AABB1` | Dropdown boxes, scrollbar track (light blue-gray control elements) |
| `#FC403B` | Close ("X") button |
| `#FFFFFF` | Primary text |

These come directly from sampling the reference images: treat them as the defaults if you don't have a strong opinion, not a hard requirement.

### Fonts

| Font | Used for | Link |
|---|---|---|
| **Newgrounds Font** | Medal Popup title only ("MEDAL UNLOCKED!") | [newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495](https://www.newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495). Free and self-hostable, with the .otf inside the zip |
| **Pakenham** | Panel headers only ("High Scores", "Select Slot to Save/Load") | Commercially licensed, so it isn't ours to link or ship. Use the fallback chain below instead |
| **Montserrat Bold** (recommended) | Point values, medal names, save-slot dates | [fonts.google.com/specimen/Montserrat](https://fonts.google.com/specimen/Montserrat). Free and self-hostable |
| **Liberation Sans** | Body text: scoreboard rows, save-slot file sizes | [fonts.adobe.com/fonts/liberation-sans](https://fonts.adobe.com/fonts/liberation-sans) |

> **Panel headers vs. the Medal Popup title.** Only the Medal Popup's "MEDAL UNLOCKED!" uses the custom **Newgrounds Font**. Panel headers ("High Scores", "Select Slot to Save/Load") use **Pakenham**, which is the header font from newgrounds.com's own stack. Pakenham is commercially licensed and isn't ours to ship or link, so panel-header implementations should fall back the same way the site itself does, to `"Arial Narrow", Tahoma, Verdana, Geneva, Arial, Helvetica, sans-serif`, rather than substituting the Newgrounds Font. The Newgrounds Font is the one exception to the "link, don't ship" rule above: its license allows shipping the actual file, so Medal Popup implementations can self-host `NewgroundsFont-Regular.otf` directly.

The original AS3 components used **Creato Display Bold** ([dafont.com/creato-display.font](https://www.dafont.com/creato-display.font)) for point values, medal names, and save-slot dates, but it's commercially licensed and can't be shipped or self-hosted in a public repo. Montserrat Bold above is the recommended substitute going forward, not a fallback of last resort, and any similar free bold grotesque works just as well. Liberation Sans stays a linked font rather than a shipped one, for body text.

---

### modern_connector

There's no reference screenshot for this one, the way there is for the three below. It's more of a state machine than a fixed layout, so the description here is the closest thing to a spec.

It follows the AS3 Connector component's frame-label state machine: `preloader -> generalLoading -> sessionConfirm | loginRequired -> waitingForUser -> welcome -> metaLoading -> finished`, plus error states for missing credentials, an out-of-date client, a blocked host, a cancelled login, and a generic session error. Two AS3-only concepts, "no session" and "expired session", both collapse onto the gateway's `checkSession()` contract instead of needing states of their own.

**Panel chrome:** the same rounded dark panel, 2px outline, and drop shadow as the Scoreboard and Cloud Save panels below, but with **no header bar**. Unlike those two, the Connector has no persistent title, so each state's own heading text does that job. There's no X/close button either, since this component gates access to the rest of the game and there's nothing behind it yet to dismiss back to.

**Text:** heading and body copy both in Liberation Sans. This is a flow of transient status and prompt text, not a titled panel like the other three, so neither the Medal Popup's Newgrounds Font nor the panel headers' Pakenham (see Fonts above) applies to any state here.

**Layout (per state):** a centered heading, optional centered body copy below it, an optional spinner (loading/waiting states only), and zero, one, or two centered pill buttons at the bottom.

| State | Heading | Body | Spinner | Buttons |
|---|---|---|---|---|
| Preloader / general loading / meta loading | "Starting..." / "Loading..." / "Loading your data..." | none | Yes | none |
| Missing credentials | "Configuration Error" | Missing App ID/Encryption Key message | none | none |
| New version available | "A new version of this app is available" | none | none | "Open New Version" |
| Host blocked | "This is an illegal copy of this game." | none | none | "Play legal version" |
| Session confirm (saved session) | "Logged in as {username}" | none | none | "Continue" / "Sign Out" |
| Login required | "You Are Not Logged In" | "This game uses features that require a Newgrounds login. Would you like to sign in now?" | none | "Yes" / "No" |
| Waiting for user | "Waiting for user to log in..." | none | Yes | "Cancel" |
| Welcome (fresh login) | "Welcome {username}" | none | none | none |
| Finished | "Connected as {username}." | none | none | none |
| Login cancelled | "Login Cancelled" | "The login attempt was cancelled." | none | "Try Again" |
| Session error | "Session Error" | the gateway's error message | none | "Try Again" |

The original AS3 component used a horizontal loading bar for its loading states and a rotating ring for the polling states. Simplifying every loading and waiting state down to a single rotating arc spinner (`Colors.accent`, roughly 14px radius) works just as well. Either is fine, since nothing about the spinner shape is what makes a component feel like Newgrounds.

**Timing:** while waiting for the user to finish logging in, poll `checkSession()` every 2s until it resolves, and hold the "Welcome" state for 1.5s before moving on to the meta-data load. Both are timer-based rather than frame-based, so they're independent of framerate.

**Required hook:** host code needs to know when the whole flow is done, so it can start the actual game or hide the connector UI. Give it a single "completed" event or callback carrying the resolved user, or nothing at all for a guest who declined to log in. There's no separate dismiss or cancel hook the way the other panels have one, because the Connector *is* the gate rather than an overlay on top of something already running.

---

### modern_medal_unlock

![Modern medal unlock](img/modern_medal_unlock.png)

A compact horizontal banner, with the native asset at roughly 340x66. It's usually centered near the bottom of the screen, and the expand/collapse animation below is anchored to that center point. The banner grows outward in both directions from its horizontal center, rather than sliding in from an edge.

**Assets:**
- Icon: any of the difficulty icons (flat yellow silhouettes, star through crown, roughly easiest to hardest; recolor to taste), each available as PNG or SVG: [1](assets/icons/medal_difficulty_1_icon.png) ([svg](assets/icons/medal_difficulty_1_icon.svg)), [2](assets/icons/medal_difficulty_2_icon.png) ([svg](assets/icons/medal_difficulty_2_icon.svg)), [3](assets/icons/medal_difficulty_3_icon.png) ([svg](assets/icons/medal_difficulty_3_icon.svg)), [4](assets/icons/medal_difficulty_4_icon.png) ([svg](assets/icons/medal_difficulty_4_icon.svg)), [5](assets/icons/medal_difficulty_5_icon.png) ([svg](assets/icons/medal_difficulty_5_icon.svg))
- Background: [modern_medal_bg.png](assets/backgrounds/modern_medal_bg.png)
- Sounds: [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3), [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3)

**Text:** "MEDAL UNLOCKED!" in the Newgrounds Font (see Fonts above). The points value ("100pts") and the medal name ("Medal Name Goes Here!!!!") are in Montserrat Bold, which was Creato Display Bold in the AS3 original.

**Precise layout**, taken from the AS3 source, with all coordinates relative to the banner's own top-left corner:

| Element | Position | Size / font | Color |
|---|---|---|---|
| Difficulty icon | x=16, y=16 | 36x29 (crown, difficulty 5; other difficulties share the same box) | n/a |
| "MEDAL UNLOCKED!" label | x=64, y=14 | 14pt, Newgrounds Font | `#FFFFFF` |
| Points value ("100pts") | x=174, y=12 | 12pt bold, Montserrat Bold | `#FFFF00` |
| Medal name | x=62, y=27 | 18pt bold, Montserrat Bold | `#FFFFFF` |

> Treat these as the *design intent*, not literal pixel coordinates to copy into an HTML or canvas engine. Flash text fields carry their own internal leading and padding that DOM and canvas text APIs don't reproduce, so a straight port lands a few pixels off. Expect to start from these numbers and then nudge them until the result matches by eye. Adding about 1px of letter-spacing to the title, which the AS3 field doesn't have, is one adjustment that helps in a canvas engine.

**Animation timeline** (assuming 60fps; convert frame counts to duration for other frame rates):

| Step | What happens | Duration | Easing |
|---|---|---|---|
| 1 | Start state: whole banner tinted 100% white, collapsed to ~22px wide at full height (a bar) | n/a | n/a |
| 2 | Play [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3) (respect global sound/volume settings) | n/a | n/a |
| 3 | Tween width from collapsed to 100% | ~10 frames (~167ms) | Ease out |
| 4 | Tween white tint from 100% to 0%, revealing the full art | ~10 frames (~167ms) | Ease out |
| 5 | Hold | 1.5s (**timer-based**, not frame-based, so it's independent of framerate) | n/a |
| 6 | Play [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3) (respect global sound/volume settings) | n/a | n/a |
| 7 | Tween white tint from 0% to 100% | ~10 frames | Ease in |
| 8 | Tween width from 100% to collapsed (~22px) | ~10 frames | Ease in |

**Missed-unlock recovery (local-storage fallback):** a medal the player already earned shouldn't silently disappear just because the request never got confirmed. That happens when they're offline, when the connection drops mid-request, or when the tab closes before the response arrives.

The pattern below works in any engine. See [Where local-storage resilience belongs](#where-local-storage-resilience-belongs) for which layer of your library should own it.

- Keep a durable "pending" buffer of medal ids that have been *requested* but not yet *confirmed*. An in-memory queue isn't enough, since the whole point is surviving a dropped connection or a closed tab.
- Record the ids **before** the request goes out, not after it settles, so a crash or a reload mid-request still leaves them behind for a later retry.
- Drop an id from the buffer as soon as the gateway has **adjudicated** that specific medal, whether it said yes or no. The buffer is there to survive connectivity failures, and nothing else. Once a response comes back that actually reached the server, retrying cannot change the answer. Decide this per id rather than per request, since a batch can partially succeed.
- Missed-unlock recovery is **active**, unlike the save-manager's passive sync below. Poll the buffer in the background, roughly every 30s, and retry whatever's still there, regardless of what the player is doing. No single unlock ever waits on that poll: a fresh request always sends immediately, and the background pass exists only to recover requests a *previous* attempt never got confirmation for.
- Track which ids are currently out on a live request, whether that's a foreground call or an earlier retry pass, and skip those in the retry pass. Otherwise the background poll fires duplicates for medals that are already in flight.
- A failed retry pass, because the player is still offline or the server is still down, should never surface as an error to the host game, and should never be allowed to kill the timer. Swallow it and let the next scheduled pass try again.

Retain an id only while the medal's fate is still unknown: no response came back at all, the whole request was rejected before any component ran, or the call was blocked on the session with error `102`, `104`, `110`, or `111`. That last group matters more than it looks. `Medal.unlock` requires a login, so an unlock attempted while signed out is refused before it's ever sent, and a player who earns a medal as a guest and signs in later should still get it.

Everything else gets dropped. An id that came back rejected on its own merits, `202` (`INVALID_MEDAL_ID`) most of all, has been looked at and turned down, so retrying it forever accomplishes nothing. With that rule you don't need a retry cap, an attempt counter, or a maximum age, because the only thing that can retry indefinitely is a genuine connectivity failure, which is exactly what should.

---

### modern_scoreboard

![Full scoreboard](img/modern_scoreboard_full.png) ![Single-board scoreboard](img/modern_scoreboard_single.png) ![Minimal scoreboard](img/modern_scoreboard_minimal.png)

Three variants, same visual language:

| Variant | Includes |
|---|---|
| **Full** | Board-switcher dropdown + social filter buttons (My Best / Friends / Everyone) + period buttons (Today / Week / Month / Year / All) |
| **Single** | Social filter buttons + period buttons, but no board dropdown (fixed board name shown as a label) |
| **Minimal** | Just the ranked list for one board/social view/period, no controls |

**Assets:** UI chrome (panel frame, buttons, dropdown, scrollbar pieces) can be derived from [modern_elements.png](assets/backgrounds/modern_elements.png).

**Text:** the "High Scores" title uses Pakenham, or rather its fallback chain, since Pakenham itself can't be shipped (see Fonts above). Everything else, meaning the board name, tab labels, period labels, usernames, and scores, is Liberation Sans.

**Header anchor:** the title is set at **26pt** in Pakenham or its fallback chain, which is what produces the roughly 19px cap-height you see in the reference art. It sits about 14px in from the left panel edge, vertically centered in the roughly 40px header bar, leaving about 10px of clearance above and below the capital-letter height before the divider line at the bottom of the bar. This is the canonical header treatment. Every other panel with a title in this bar, including the save manager below, should match that size exactly at 26pt, rather than a smaller size that just approximates the cap-height on its own.

**Sizing**, taken from the reference art at a roughly 604px-wide panel: header bar about 40px tall, filter and period control row about 40px tall, and list rows about 34px tall each.

**States:**
- Active tab/period button: `#FDA238` fill with dark text
- Inactive tab/period button: dark panel color with light text
- Alternating row background for readability: `#0F0B0C` / `#221F20`
- Selected/hovered row: lighter `#3F3B3C`-ish gray
- **Logged out, viewing My Best or Friends:** both of those filters need a signed-in session, since Friends is relative to whoever is signed in, and Everyone is the only filter a logged-out player can actually query. If the player picks one of the other two without being logged in, show an explanatory empty state, like "Sign in to see your best scores", instead of a blank or empty-looking list.

There's no standard animation or sound defined for this component. It's a static panel.

**Required hook:** the X button needs to notify host code when the user closes the scoreboard (callback/event), so the game can resume, hide an overlay, etc.

---

### modern_save_manager

![Save manager (3 slots)](img/modern_save_manager.png) ![Save manager, supporter (5+ slots)](img/modern_save_manager_supporter.png)

Used for **both** saving and loading, so the header text should say which operation is in progress. Something like "Select Slot to Save" versus "Select Slot to Load".

Games get 3 save slots by default. Newgrounds supporters can unlock more, up to 10, so the **supporter variant** adds a scrollbar to the slot list to handle that. The base variant doesn't need one.

**Assets:** derived from [modern_elements.png](assets/backgrounds/modern_elements.png), which is the same sprite sheet as the scoreboard. Slot rows, number-badge circles, and scrollbar track, thumb, and arrows all reuse those pieces.

**Text:** the header ("Select Slot to Save/Load") uses the same font **at the same 26pt size** as the scoreboard's "High Scores" header, meaning Pakenham or its fallback chain (see Fonts above). Set the point size directly to 26pt rather than scaling to match the cap-height by eye. Left inset about 14px, vertically centered in the roughly 40px header bar, identical to the scoreboard. Note that the sample images show this header noticeably smaller than the scoreboard's, and sitting flush against the top edge rather than centered in the bar. The scoreboard header is the canonical one, so correct the save manager to match it and not the other way around. The date ("Feb 24, 2026") is in Montserrat Bold, which was Creato Display Bold in the AS3 original, and the file size ("932.6 kb") is in Liberation Sans.

**Slot row states** (visible in the reference art):
- **Default slot:** `#2C2527` row background, `#FDA238` filled circle for the slot number
- **Selected/hovered slot:** lighter `#666666` row background, with the slot-number circle switching to a dark fill for contrast against the lighter row
- **Empty slot, Load mode:** there's nothing to load, so it should read as disabled rather than actionable. Dim the row and number-badge and label it, with something like "-EMPTY-", instead of leaving it looking like a normal clickable slot.

**Save/Load action flow:** clicking an occupied slot in Save mode should confirm before overwriting, with a "Replace this save?" Yes/No prompt or something similar, rather than saving right away. A fresh or empty slot in Save mode, and any slot in Load mode, goes straight through. Once the write or read is confirmed, either from the confirm step or immediately for a plain click, show a brief busy or spinner state while it completes, then either a success flash or an error message on failure. That's the same confirm, then busy, then success-or-error progression the AS3 component uses internally.

**Required hook:** same as the scoreboard. The X button needs a callback or event so host code knows the panel was dismissed, and since this panel is also used for saving, it should ideally distinguish "closed without choosing" from "slot selected". The save-completed and load-completed hooks should also report whether the operation actually round-tripped to the cloud or stayed local-only (see Local-storage fallback below), so host code can reflect that back to the player if it wants to.

**Local-storage fallback:** the save manager should always render and function off local storage, whether or not the player is logged in or currently online. Never show a blocking "sign in" screen in place of the slot list. A game developer adopting this component reasonably expects saving and loading to keep working even when the player drops offline mid-session.

The pattern below works in any engine. See [Where local-storage resilience belongs](#where-local-storage-resilience-belongs) for which layer of your library should own it.

*Storing it*

- Keep two things per slot: a small **registry** of metadata (`size`, `datetime`, and whether the slot has data) and the **payload** itself. Store them under separate keys, one payload key per slot. That mirrors the gateway's own split between `CloudSave.loadSlots`, which returns metadata for every slot, and `CloudSave.loadSlot`, which fetches one slot's data, and it means updating one slot's payload never rewrites every other slot's metadata.
- **Scope every key by App ID**, exactly like the session storage key described in [AppState](NewgroundsIO.AppState). Apps hosted on the same domain share a storage space, so an unscoped key means every game using your library writes over the same saves.
- Write the **payload before the registry**. If the payload write fails, usually because it's the larger of the two and hit a quota limit, the registry is left untouched rather than claiming a slot has data that was never actually stored.
- Treat unreadable stored data as absent, not as an error. If the registry won't parse, return an empty one and carry on. Corrupt local state should degrade to "no local copy", never crash the save manager.
- Local writes fail for real reasons: quota exceeded, private browsing, storage disabled by the user. Handle that as "the local leg failed" and keep going, rather than letting it throw out of the save.

*Merging cloud and local*

- Stamp every local write with a valid ISO 8601 `datetime`, mirroring the cloud API's own `datetime` field. That's the only thing making local and cloud freshness comparable.
- When a slot has both copies, compare `datetime` and use whichever is newer for display and for Load. On an exact tie, prefer the cloud copy, since a round-tripped save is the more complete state.
- Build the list across your **full slot id range**, not just the ids the cloud returned. A slot that only exists locally still needs a row, and a contiguous id-ordered list is much easier for the UI to work with than a sparse one.
- **Record which copy won, at the moment you build the list, and have Load consult that record** instead of recomputing freshness on its own. If the two calculations ever disagree, the row shows a cloud badge while Load quietly reads the local copy, or the reverse, and that's a genuinely confusing bug to chase.

*Reading and writing*

- Sync is **passive only**. Never auto-push a fresher local save to the cloud in the background. The freshest copy is simply used for display and Load, and it only reaches the cloud on the player's next explicit Save for that slot. No retry or conflict-resolution machinery required.
- On Save, write locally first, then try the cloud write. If the cloud write fails, because the player is offline, not logged in, or hit a transient error, but the local write succeeded, still report success to the host game and flag it as local-only (see the cloud-icon badge below, and the required-hook note above). Only report an outright failure when *both* legs failed.
- On Load, fetch whichever copy the merge selected. If that fetch then fails unexpectedly, because the network dropped between listing and loading, fall back to the other copy if one exists rather than failing the whole Load.
- When a Load does come from the cloud, write the payload to local storage on the way through, as a write-through cache. A player who goes offline later then still has their last save available.
- Clearing a slot follows the same dual-write shape as Save: clear locally, clear on the cloud, and only report failure if both legs failed.

**Cloud-backed indicator:** show a small cloud icon ([cloud_save_icon.svg](assets/icons/cloud_save_icon.svg)) in the upper-right corner of a slot row, inset about 8px from the row's top and right edges, whenever the version currently being shown for that slot is cloud-backed. Leave the icon off entirely when the slot is local-only or genuinely empty, with no placeholder or greyed-out state. The absence of the icon is itself the "local-only" signal, so there's no need for a separate empty-state treatment.

---

## Where local-storage resilience belongs

The two patterns above, missed-unlock recovery and the save-slot local fallback, are described in this guide because the prefabs are what makes them visible to a player. They are not really component concerns, though, and building them into a prefab is the wrong call. Two prefabs that each keep their own local save cache will disagree with each other, and a game that uses your library without the prefabs gets none of the resilience at all.

Both belong in the library. Here's how the layers divide up:

**Not Core, and not the models.** Core has one job: turn a Request into a Response that reflects what the gateway actually said. Give it a branch that answers from local storage instead of sending, and a `Response` no longer means "this is what the server told us", which is the property everything downstream is built on. The models are declarative in the same way. Keep both specialized.

**Medal unlock retries belong on [NGIO](NGIO).** It already owns the only background timer in the library, the `KEEP_ALIVE_TIME` ping that [`startKeepAliveTimer()`](NGIO#startkeepalivetimer) drives, so periodic maintenance work already lives there and needs no new machinery. It already exposes the unlock entry point that would be retried. And it needs no change to any model: the pending buffer is a list of ids, which nothing else has to know about. This one is a clean fit.

**Save-slot caching and merging belong on [AppState](NewgroundsIO.AppState).** That's already the cache for save slots, and `setValueFromResult()` is already the merge point, matching incoming slots to cached ones by `id` and updating them in place. Reconciling against a locally-persisted copy is the same operation with one more source. Putting it anywhere else means a second cache that has to be kept honest against the first.

This one does come with a cost worth going in with your eyes open. The `SaveSlot` model describes a *cloud* slot: its `size`, `datetime`, and `url` are the server's. Once a locally-saved copy can win the merge, a `SaveSlot` handed back by `getSaveSlots()` may describe data that has never been to the server, and its `url` will be empty because there's nothing to fetch. So the model needs to say which copy it's describing, whether that's a `source` of cloud or local, or an `isLocalOnly` flag. The prefab needs that value anyway to decide whether to draw the cloud badge, so it isn't overhead invented for the library's benefit. Just be aware it's a change to a generated model, not a free addition.

**Both need somewhere to put bytes.** Sessions already solved this: [AppState](NewgroundsIO.AppState) persists a session id, and a library that doesn't reach for browser APIs directly does it through a small injected storage interface. Generalize that same interface to hold arbitrary keyed data rather than adding a second, separate storage path.

---

## Quick Asset Reference

| Path | Contents |
|---|---|
| [medal_difficulty_1_icon.png](assets/icons/medal_difficulty_1_icon.png) / [.svg](assets/icons/medal_difficulty_1_icon.svg) | Difficulty icon 1: star |
| [medal_difficulty_2_icon.png](assets/icons/medal_difficulty_2_icon.png) / [.svg](assets/icons/medal_difficulty_2_icon.svg) | Difficulty icon 2: trophy |
| [medal_difficulty_3_icon.png](assets/icons/medal_difficulty_3_icon.png) / [.svg](assets/icons/medal_difficulty_3_icon.svg) | Difficulty icon 3: trophy |
| [medal_difficulty_4_icon.png](assets/icons/medal_difficulty_4_icon.png) / [.svg](assets/icons/medal_difficulty_4_icon.svg) | Difficulty icon 4: stack |
| [medal_difficulty_5_icon.png](assets/icons/medal_difficulty_5_icon.png) / [.svg](assets/icons/medal_difficulty_5_icon.svg) | Difficulty icon 5: crown |
| [cloud_save_icon.png](assets/icons/cloud_save_icon.png) / [.svg](assets/icons/cloud_save_icon.svg) | Save-slot cloud-backed indicator badge |
| [modern_medal_bg.png](assets/backgrounds/modern_medal_bg.png) | Medal unlock banner background |
| [modern_elements.png](assets/backgrounds/modern_elements.png) | Scoreboard/save-manager UI chrome sprite sheet (panels, buttons, dropdown, scrollbar) |
| [classic_medal_bg.png](assets/backgrounds/classic_medal_bg.png) | Classic medal popup corner-bracket frame |
| [classic_background.png](assets/backgrounds/classic_background.png) | Classic dark texture background |
| [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3) / [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3) | Medal unlock sound effects |
