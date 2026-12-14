# Remote Trackpad — design contract

Shared by the phone page (`index.html`) and the desktop window (`desktop.html`).

- **Audience:** one person controlling their own Windows PC from the couch/bed, phone in one hand.
- **Phone primary task:** move the cursor and click without looking at the phone. Typing and shortcuts are secondary and live in sheets, never on top of the pad.
- **Desktop primary task:** connect a phone (QR) and always see who is controlling the PC, with pause and disconnect one click away.
- **Category default / its opposite:** remote apps either fill the screen with a remote-control button grid, or show a bare grey rectangle. This one: the pad is the product and takes all spare space; everything else is a thumb-reach row and sheets that slide in under it.

## Tokens

| Token | Value | Use |
|---|---|---|
| `--bg` | `#0f1013` | page |
| `--s1` | `#17181c` | surfaces (pad, sheets, cards) |
| `--s2` | `#1f2126` | raised controls |
| `--line` | `#2a2d33` | borders |
| `--txt` | `#e8e9ec` | text |
| `--dim` | `#8e929b` | secondary text (AA on `--bg` and `--s1`) |
| `--acc` | `#f2b84b` | THE accent: active/pressed state, primary action, focus ring |
| `--on-acc` | `#1d1503` | text on accent |
| `--ok` | `#3ecf8e` | connected (semantic only) |
| `--bad` | `#f07167` | error / disconnect (semantic only) |

- One grey family (cool neutral). One accent.
- Radius scale: **8** keys and inputs · **14** surfaces, big buttons, sheets · **999** pills and switches. Nothing else.
- Type: system UI font (Segoe UI Variable / Roboto / SF). Ramp 12 · 14 · 16 · 20 · 28.
- Icons: inline SVG, 24 grid, 1.75 stroke, round caps. No emoji in chrome.
- Motion: sheets 220 ms ease-out `cubic-bezier(.23,1,.32,1)`; press feedback on press-in, background change only. `prefers-reduced-motion` → no slide.
