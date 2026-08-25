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
| **Newgrounds Font** | Component titles ("MEDAL UNLOCKED!" confirmed against the AS3 source; "High Scores" / "Select Slot to Save/Load" almost certainly the same, but not independently re-verified since this correction) | [newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495](https://www.newgrounds.com/dump/item/f858f852e56f5dda50ae2aa869455495) — free, self-hostable (.otf inside the zip) |
| **Montserrat Bold** (recommended) | Point values, medal names, save-slot dates | [fonts.google.com/specimen/Montserrat](https://fonts.google.com/specimen/Montserrat) — free, self-hostable, what the Phaser sample actually ships |
| **Liberation Sans** | Body text: scoreboard rows, save-slot file sizes | [fonts.adobe.com/fonts/liberation-sans](https://fonts.adobe.com/fonts/liberation-sans) |

> **Correction:** earlier drafts of this guide listed the title font as "Pakenham" -- that was a mis-ID from the visual style alone, not from checking the actual AS3 source. It's really the **Newgrounds Font** above, a custom font made for Newgrounds itself. Unlike Pakenham/Creato Display Bold, its license permits shipping the actual font file (not just linking to it), so implementations can self-host `NewgroundsFont-Regular.otf` directly rather than substituting.

The original AS3 components used **Creato Display Bold** ([dafont.com/creato-display.font](https://www.dafont.com/creato-display.font)) for point values/medal names/save-slot dates, but it's commercially licensed and can't be shipped or self-hosted in a public sample repo. Montserrat Bold above is the recommended substitute going forward (that's what the Phaser sample actually uses) rather than a fallback of last resort — any similar free bold grotesque works too. Liberation Sans remains a linked, not shipped, font for body text.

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

**Text:** "High Scores" title in the Newgrounds Font (see Fonts above); everything else (board name, tab labels, period labels, usernames, scores) in Liberation Sans.

**Header anchor:** the title is set at **26pt** (Newgrounds Font), which is what produces the ~19px cap-height visible in the reference art. It has a ~14px left inset from the panel edge, vertically centered in the ~40px header bar (roughly 10px of clearance above and below the capital-letter height, before the divider line at the bar's bottom edge). This is the canonical header treatment; every other panel with a title in this bar (including the save manager, below) should match this size exactly, 26pt, not a smaller size that merely approximates the cap-height in isolation.

**Sizing (from the reference art, ~604px-wide panel):** header bar ~40px tall, filter/period control row ~40px tall, list rows ~34px tall each.

**States:**
- Active tab/period button: `#FDA238` fill with dark text
- Inactive tab/period button: dark panel color with light text
- Alternating row background for readability: `#0F0B0C` / `#221F20`
- Selected/hovered row: lighter `#3F3B3C`-ish gray

No standard animation or sound is defined for this component; it's a static panel.

**Required hook:** the X button needs to notify host code when the user closes the scoreboard (callback/event), so the game can resume, hide an overlay, etc.

---

### modern_save_manager

![Save manager (3 slots)](img/modern_save_manager.png) ![Save manager, supporter (5+ slots)](img/modern_save_manager_supporter.png)

Used for **both** saving and loading: the header text should reflect which operation is in progress (e.g. "Select Slot to Save" vs "Select Slot to Load").

Games get 3 save slots by default. Newgrounds supporters can unlock more (up to 10); the **supporter variant** adds a scrollbar to the slot list to accommodate that, and the base variant doesn't need one.

**Assets:** derived from [modern_elements.png](assets/backgrounds/modern_elements.png) (same sprite sheet as the scoreboard: slot rows, number-badge circles, scrollbar track/thumb/arrows all reuse these pieces).

**Text:** the header ("Select Slot to Save/Load") uses the same font **at the same 26pt size** as the scoreboard's "High Scores" header: the Newgrounds Font (see Fonts above). Set the point size directly to 26pt, don't scale to match the cap-height by eye. Left inset ~14px, vertically centered in the ~40px header bar, identical to the scoreboard. The sample images currently show this header noticeably smaller than the scoreboard's, and sitting flush against the top edge instead of centered in the bar; treat the scoreboard header as canonical and correct the save manager to match it, not the other way around. The date ("Feb 24, 2026") is in Montserrat Bold (AS3 original: Creato Display Bold); the file size ("932.6 kb") is in Liberation Sans.

**Slot row states** (visible in the reference art):
- **Default slot:** `#2C2527` row background, `#FDA238` filled circle for the slot number
- **Selected/hovered slot:** lighter `#666666` row background, with the slot-number circle switching to a dark fill for contrast against the lighter row

**Required hook:** same as the scoreboard: the X button needs a callback/event so host code knows the panel was dismissed (and, since this is also used for saving, ideally distinguishes "closed without choosing" from "slot selected").

---

## Quick Asset Reference

| Path | Contents |
|---|---|
| [medal_difficulty_1_icon.png](assets/icons/medal_difficulty_1_icon.png) / [.svg](assets/icons/medal_difficulty_1_icon.svg) | Difficulty icon 1: star |
| [medal_difficulty_2_icon.png](assets/icons/medal_difficulty_2_icon.png) / [.svg](assets/icons/medal_difficulty_2_icon.svg) | Difficulty icon 2: trophy |
| [medal_difficulty_3_icon.png](assets/icons/medal_difficulty_3_icon.png) / [.svg](assets/icons/medal_difficulty_3_icon.svg) | Difficulty icon 3: trophy |
| [medal_difficulty_4_icon.png](assets/icons/medal_difficulty_4_icon.png) / [.svg](assets/icons/medal_difficulty_4_icon.svg) | Difficulty icon 4: stack |
| [medal_difficulty_5_icon.png](assets/icons/medal_difficulty_5_icon.png) / [.svg](assets/icons/medal_difficulty_5_icon.svg) | Difficulty icon 5: crown |
| [modern_medal_bg.png](assets/backgrounds/modern_medal_bg.png) | Medal unlock banner background |
| [modern_elements.png](assets/backgrounds/modern_elements.png) | Scoreboard/save-manager UI chrome sprite sheet (panels, buttons, dropdown, scrollbar) |
| [classic_medal_bg.png](assets/backgrounds/classic_medal_bg.png) | Classic medal popup corner-bracket frame |
| [classic_background.png](assets/backgrounds/classic_background.png) | Classic dark texture background |
| [medal_popop_in.mp3](assets/sounds/medal_popop_in.mp3) / [medal_popop_out.mp3](assets/sounds/medal_popop_out.mp3) | Medal unlock sound effects |
