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
- **Animations assume 60fps.** Where a frame count is given below, it's relative to a 60fps timeline. If your engine ticks at a different rate, convert by duration (frames ÷ 60) rather than by frame count.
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
| **Newgrounds Font** | Medal Popup title only ("MEDAL UNLOCKED!"), confirmed against the AS3 source | [newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495](https://www.newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495) — free, self-hostable (.otf inside the zip) |
| **Pakenham** | Panel headers only ("High Scores", "Select Slot to Save/Load"), confirmed against newgrounds.com's own header font stack (`headerfont, Pakenham, "Arial Narrow", Tahoma, Verdana, Geneva, Arial, Helvetica, sans-serif`, read from a live page's computed CSS) | commercially licensed — not ours to link or ship; use the fallback chain below instead |
| **Montserrat Bold** (recommended) | Point values, medal names, save-slot dates | [fonts.google.com/specimen/Montserrat](https://fonts.google.com/specimen/Montserrat) — free, self-hostable, what the Phaser sample actually ships |
| **Liberation Sans** | Body text: scoreboard rows, save-slot file sizes | [fonts.adobe.com/fonts/liberation-sans](https://fonts.adobe.com/fonts/liberation-sans) |

> **Correction (updated):** earlier drafts of this guide listed every component title as "Pakenham," a mis-ID from the visual style alone. A later pass corrected that to **Newgrounds Font** — but only the Medal Popup was actually checked against the AS3 source at that point; panel headers got swept into the same correction by assumption, not verification. Reading newgrounds.com's own live CSS settled it the other way for those: **panel headers really do use Pakenham**, the site's real header font stack, and only the Medal Popup's "MEDAL UNLOCKED!" is the custom Newgrounds Font. Since Pakenham is commercially licensed and isn't ours to ship or link, panel-header implementations should use the same fallback chain the real site already falls back to (`"Arial Narrow", Tahoma, Verdana, Geneva, Arial, Helvetica, sans-serif`) rather than substituting the Newgrounds Font. The Newgrounds Font itself is the exception to the "link, don't ship" rule above: unlike Pakenham/Creato Display Bold, its license permits shipping the actual font file, so Medal Popup implementations can self-host `NewgroundsFont-Regular.otf` directly.

The original AS3 components used **Creato Display Bold** ([dafont.com/creato-display.font](https://www.dafont.com/creato-display.font)) for point values/medal names/save-slot dates, but it's commercially licensed and can't be shipped or self-hosted in a public sample repo. Montserrat Bold above is the recommended substitute going forward (that's what the Phaser sample actually uses) rather than a fallback of last resort — any similar free bold grotesque works too. Liberation Sans remains a linked, not shipped, font for body text.

---

### modern_connector

No reference screenshot exists yet for this component the way the other three below have one — it's a state machine more than a fixed layout, so the description here (matching the TS/Phaser sample) is the closest thing to a spec for now.

Mirrors the AS3 Connector component's frame-label state machine (`preloader -> generalLoading -> sessionConfirm | loginRequired -> waitingForUser -> welcome -> metaLoading -> finished`, plus error states for missing credentials, an out-of-date client, a blocked host, a cancelled login, and a generic session error). Two AS3-only concepts, "no session" and "expired session," both collapse onto the gateway's `checkSession()` contract rather than needing their own states.

**Panel chrome:** the same rounded dark panel, 2px outline, and drop shadow as the Scoreboard/Cloud Save panels below, but with **no header bar** — unlike those two, the Connector has no persistent title, so each state's own heading text serves that role instead. There's also no X/close button: this component gates access to the rest of the game, so there's nothing behind it yet to dismiss back to.

**Text:** heading and body copy both in Liberation Sans — this is a flow of transient status/prompt text, not a titled panel like the other three, so neither the Medal Popup's Newgrounds Font nor the panel headers' Pakenham (see Fonts above) applies to any state here.

**Layout (per state):** a centered heading, optional centered body copy below it, an optional spinner (loading/waiting states only), and zero, one, or two centered pill buttons at the bottom.

| State | Heading | Body | Spinner | Buttons |
|---|---|---|---|---|
| Preloader / general loading / meta loading | "Starting…" / "Loading…" / "Loading your data…" | — | Yes | — |
| Missing credentials | "Configuration Error" | Missing App ID/Encryption Key message | — | — |
| New version available | "A new version of this app is available" | — | — | "Open New Version" |
| Host blocked | "This is an illegal copy of this game." | — | — | "Play legal version" |
| Session confirm (saved session) | "Logged in as {username}" | — | — | "Continue" / "Sign Out" |
| Login required | "You Are Not Logged In" | "This game uses features that require a Newgrounds login. Would you like to sign in now?" | — | "Yes" / "No" |
| Waiting for user | "Waiting for user to log in…" | — | Yes | "Cancel" |
| Welcome (fresh login) | "Welcome {username}" | — | — | — |
| Finished | "Connected as {username}." | — | — | — |
| Login cancelled | "Login Cancelled" | "The login attempt was cancelled." | — | "Try Again" |
| Session error | "Session Error" | the gateway's error message | — | "Try Again" |

The original AS3 component used a horizontal loading bar for its loading states and a rotating ring for the polling states; this sample simplifies every loading/waiting state to one rotating arc spinner (`Colors.accent`, ~14px radius) instead. Treat either as acceptable — nothing about the spinner shape is load-bearing to "feeling like Newgrounds."

**Timing:** while waiting for the user to finish logging in, poll `checkSession()` every 2s until it resolves; hold the "Welcome" state for 1.5s before proceeding to the meta-data load. Both are timer-based, not frame-based, so they're independent of framerate.

**Required hook:** host code needs to know when the whole flow is done — a single "completed" event/callback carrying the resolved user (or nothing, for a guest who declined login) — so it can start the actual game or hide the connector UI. There's no separate dismiss/cancel hook the way the other panels have one: the Connector *is* the gate, not an overlay on top of something already running.

---

### modern_medal_unlock

![Modern medal unlock](img/modern_medal_unlock.png)

A compact horizontal banner (native asset ~340×66). It's typically positioned centered near the bottom of the screen, with the expand/collapse animation below anchored to that center point: the banner grows outward in both directions from its horizontal center, not sliding in from an edge.

**Assets:**
- Icon: any of the difficulty icons (flat yellow silhouettes, star through crown, roughly easiest to hardest; recolor to taste), each available as PNG or SVG: [1](assets/icons/medal_difficulty_1_icon.png) ([svg](assets/icons/medal_difficulty_1_icon.svg)), [2](assets/icons/medal_difficulty_2_icon.png) ([svg](assets/icons/medal_difficulty_2_icon.svg)), [3](assets/icons/medal_difficulty_3_icon.png) ([svg](assets/icons/medal_difficulty_3_icon.svg)), [4](assets/icons/medal_difficulty_4_icon.png) ([svg](assets/icons/medal_difficulty_4_icon.svg)), [5](assets/icons/medal_difficulty_5_icon.png) ([svg](assets/icons/medal_difficulty_5_icon.svg))
- Background: [modern_medal_bg.png](assets/backgrounds/modern_medal_bg.png)
- Sounds: [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3), [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3)

**Text:** "MEDAL UNLOCKED!" in the Newgrounds Font (see Fonts above); the points value ("100pts") and medal name ("Medal Name Goes Here!!!!") in Montserrat Bold (AS3 original: Creato Display Bold).

**Precise layout** (measured directly from the AS3 source, all coordinates relative to the banner's own top-left corner):

| Element | Position | Size / font | Color |
|---|---|---|---|
| Difficulty icon | x=16, y=16 | 36×29 (crown, difficulty 5; other difficulties share the same box) | — |
| "MEDAL UNLOCKED!" label | x=64, y=14 | 14pt, Newgrounds Font | `#FFFFFF` |
| Points value ("100pts") | x=174, y=12 | 12pt bold, Montserrat Bold | `#FFFF00` |
| Medal name | x=62, y=27 | 18pt bold, Montserrat Bold | `#FFFFFF` |

> Treat these as the source-of-truth *design intent*, not literal pixel coordinates to copy into an HTML/canvas engine. Flash text fields carry their own internal leading/padding that DOM and canvas text APIs don't reproduce, so a straight port lands a few px off; the Phaser sample's `MedalPopupView` nudges from these exact numbers (also adding +1px letter-spacing to the title, which the AS3 field doesn't have) to match visually, then verified the result empirically against the AS3 component rather than trusting the math. Expect to do the same per-engine tuning pass elsewhere.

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

**Missed-unlock recovery (local-storage fallback):** an unlock request the player already earned must not silently disappear just because the request itself never got confirmed — offline, a dropped connection mid-request, or the tab closing before the response arrives. Recommended pattern, engine-agnostic:

- Before sending an unlock request, record the medal id(s) in a local "pending" buffer (id -> requested-but-not-confirmed). Write this **before** the request goes out, not after it settles, so a crash or reload mid-request still leaves the id behind for a later retry.
- Only remove an id from the buffer once the gateway has confirmed the unlock. Anything still buffered afterward — because the send failed outright or a response never arrived — stays queued.
- Unlike the save-manager's *passive* sync below (a fresher local save only reaches the cloud on the player's next explicit Save), missed-unlock recovery is **active**: poll the pending buffer in the background (e.g. every 30s) and retry whatever's still there, independent of any specific player action. A single unlock is never delayed waiting on this poll — a fresh request always sends immediately; the background pass exists only to recover requests a *previous* attempt never got confirmation for.
- Skip an id that's already out on a live request (foreground call or a previous retry pass) so the background poll never fires a duplicate for the same medal.
- A retry pass failing (still offline, server still down) should never surface as an error to the host game — the next scheduled pass just tries again.

*Future work:* like the save-manager's local-storage fallback below, this pattern is TS/Phaser-sample-only for now; porting it to the AS2/AS3/Unity/JS libraries is a separate follow-up project.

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

**Text:** "High Scores" title in Pakenham, i.e. its fallback chain (see Fonts above — Pakenham itself can't be shipped); everything else (board name, tab labels, period labels, usernames, scores) in Liberation Sans.

**Header anchor:** the title is set at **26pt** (Pakenham/fallback chain), which is what produces the ~19px cap-height visible in the reference art. It has a ~14px left inset from the panel edge, vertically centered in the ~40px header bar (roughly 10px of clearance above and below the capital-letter height, before the divider line at the bar's bottom edge). This is the canonical header treatment; every other panel with a title in this bar (including the save manager, below) should match this size exactly, 26pt, not a smaller size that merely approximates the cap-height in isolation.

**Sizing (from the reference art, ~604px-wide panel):** header bar ~40px tall, filter/period control row ~40px tall, list rows ~34px tall each.

**States:**
- Active tab/period button: `#FDA238` fill with dark text
- Inactive tab/period button: dark panel color with light text
- Alternating row background for readability: `#0F0B0C` / `#221F20`
- Selected/hovered row: lighter `#3F3B3C`-ish gray
- **Logged out, viewing My Best/Friends:** both filters need a signed-in session (Friends is relative to who's signed in — Everyone is the only one a logged-out player can actually query). If the player picks one of those without being logged in, show an explanatory empty state ("Sign in to see your best scores," or similar) instead of a blank or empty-looking list.

No standard animation or sound is defined for this component; it's a static panel.

**Required hook:** the X button needs to notify host code when the user closes the scoreboard (callback/event), so the game can resume, hide an overlay, etc.

---

### modern_save_manager

![Save manager (3 slots)](img/modern_save_manager.png) ![Save manager, supporter (5+ slots)](img/modern_save_manager_supporter.png)

Used for **both** saving and loading: the header text should reflect which operation is in progress (e.g. "Select Slot to Save" vs "Select Slot to Load").

Games get 3 save slots by default. Newgrounds supporters can unlock more (up to 10); the **supporter variant** adds a scrollbar to the slot list to accommodate that, and the base variant doesn't need one.

**Assets:** derived from [modern_elements.png](assets/backgrounds/modern_elements.png) (same sprite sheet as the scoreboard: slot rows, number-badge circles, scrollbar track/thumb/arrows all reuse these pieces).

**Text:** the header ("Select Slot to Save/Load") uses the same font **at the same 26pt size** as the scoreboard's "High Scores" header: Pakenham, i.e. its fallback chain (see Fonts above — Pakenham itself can't be shipped). Set the point size directly to 26pt, don't scale to match the cap-height by eye. Left inset ~14px, vertically centered in the ~40px header bar, identical to the scoreboard. The sample images currently show this header noticeably smaller than the scoreboard's, and sitting flush against the top edge instead of centered in the bar; treat the scoreboard header as canonical and correct the save manager to match it, not the other way around. The date ("Feb 24, 2026") is in Montserrat Bold (AS3 original: Creato Display Bold); the file size ("932.6 kb") is in Liberation Sans.

**Slot row states** (visible in the reference art):
- **Default slot:** `#2C2527` row background, `#FDA238` filled circle for the slot number
- **Selected/hovered slot:** lighter `#666666` row background, with the slot-number circle switching to a dark fill for contrast against the lighter row
- **Empty slot, Load mode:** nothing to load, so it should read as disabled rather than actionable — dim the row/number-badge and label it (e.g. "-EMPTY-") instead of leaving it looking like a normal clickable slot.

**Save/Load action flow:** clicking an occupied slot in Save mode should confirm before overwriting ("Replace this save?" or similar, Yes/No) rather than saving immediately; a fresh/empty slot in Save mode, or any slot in Load mode, proceeds straight through. Once the write/read is confirmed (from the confirm step, or immediately for a plain click), show a brief busy/spinner state while it completes, then either a success flash or an error message on failure — the same confirm → busy → success/error progression the AS3 component uses internally, just without a screenshot to pin exact treatments to.

**Required hook:** same as the scoreboard: the X button needs a callback/event so host code knows the panel was dismissed (and, since this is also used for saving, ideally distinguishes "closed without choosing" from "slot selected"). The save/load-completed hooks should also report whether the save/load actually round-tripped to the cloud or stayed local-only (see Local-storage fallback below), so host code can reflect that back to the player if it wants to.

**Local-storage fallback:** the save manager should always render and function using local storage, whether or not the player is logged in or currently online -- never show a blocking "sign in" screen in place of the slot list. A game developer adopting this component reasonably expects saving/loading to keep working even when the player drops offline mid-session. Recommended pattern, engine-agnostic:

- Maintain a local registry (slot id -> `{ size, datetime, hasData }`) alongside whatever local payload storage your engine/platform provides. Stamp every local write with a valid ISO 8601 `datetime`, mirroring the cloud API's own `datetime` field -- this is what makes local-vs-cloud freshness comparable.
- When both a cloud and a local copy exist for a slot, compare `datetime` and use whichever is newer for display/Load. On an exact tie, prefer cloud (the more complete, round-tripped state).
- Sync is **passive only**: never auto-push a fresher local save to the cloud in the background. The freshest copy is simply used for display/Load; it only reaches the cloud on the player's next explicit Save action for that slot. No retry/conflict-resolution machinery is needed.
- On Save, write locally first, then attempt the cloud write. If the cloud write fails (offline, not logged in, transient error) but the local write succeeded, still report success to the host game -- just flag it as local-only (see the cloud-icon badge below and the required-hook note above). Only report a failure if *both* legs failed.
- On Load, prefer whichever copy the freshness comparison selected; if that copy's own fetch then fails unexpectedly, degrade to the other copy if one exists rather than failing the whole Load.
- Cloud saves/loads should also write a local copy at save time (and ideally at load time too, as a write-through cache), so a player who later goes offline still has their last save available locally.

**Cloud-backed indicator:** show a small cloud icon ([cloud_save_icon.svg](assets/icons/cloud_save_icon.svg)) in a slot row's upper-right corner, inset ~8px from the row's top and right edges, whenever the version currently being shown for that slot is cloud-backed. Omit the icon entirely when the slot is local-only (no placeholder/greyed-out state) or genuinely empty -- absence of the icon is itself the "local-only" signal, so no separate empty-state treatment is needed.

*Future work:* this local-fallback pattern is TS/Phaser-sample-only for now; porting it to the AS2/AS3/Unity/JS libraries is a separate follow-up project with its own handoff document.

---

## Quick Asset Reference

| Path | Contents |
|---|---|
| [medal_difficulty_1_icon.png](assets/icons/medal_difficulty_1_icon.png) / [.svg](assets/icons/medal_difficulty_1_icon.svg) | Difficulty icon 1: star |
| [medal_difficulty_2_icon.png](assets/icons/medal_difficulty_2_icon.png) / [.svg](assets/icons/medal_difficulty_2_icon.svg) | Difficulty icon 2: trophy |
| [medal_difficulty_3_icon.png](assets/icons/medal_difficulty_3_icon.png) / [.svg](assets/icons/medal_difficulty_3_icon.svg) | Difficulty icon 3: trophy |
| [medal_difficulty_4_icon.png](assets/icons/medal_difficulty_4_icon.png) / [.svg](assets/icons/medal_difficulty_4_icon.svg) | Difficulty icon 4: stack |
| [medal_difficulty_5_icon.png](assets/icons/medal_difficulty_5_icon.png) / [.svg](assets/icons/medal_difficulty_5_icon.svg) | Difficulty icon 5: crown |
| [cloud_save_icon.svg](assets/icons/cloud_save_icon.svg) ([.png](assets/icons/cloud_save_icon.png) pending) | Save-slot cloud-backed indicator badge |
| [modern_medal_bg.png](assets/backgrounds/modern_medal_bg.png) | Medal unlock banner background |
| [modern_elements.png](assets/backgrounds/modern_elements.png) | Scoreboard/save-manager UI chrome sprite sheet (panels, buttons, dropdown, scrollbar) |
| [classic_medal_bg.png](assets/backgrounds/classic_medal_bg.png) | Classic medal popup corner-bracket frame |
| [classic_background.png](assets/backgrounds/classic_background.png) | Classic dark texture background |
| [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3) / [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3) | Medal unlock sound effects |
