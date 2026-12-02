# Alice in Brewland — site

One-page site for the Alice in Brewland brunch café (Rua do Almada 334, Porto). Concept: *the scroll is the fall*. See `../DESIGN-PLAN.md`.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # type-check + production bundle in dist/
npm run preview    # serve dist/
```

## Stack

Vite 5 · TypeScript · GSAP 3.15 (ScrollTrigger, SplitText, Draggable, Inertia, MotionPath) · Lenis · three.js

## Layout of `src/`

- `main.ts` — preloader (pocket watch) and boot order
- `scroll.ts` — Lenis + ScrollTrigger sync, reduced-motion and touch flags
- `reveal.ts` — masked line reveals, chapter rules that draw in
- `cursor.ts` — ring cursor with parchment labels (`data-cursor`)
- `webgl/tunnel.ts` — the rabbit hole's front door: decides whether this device gets the drawn well, and fetches it after the page is up
- `webgl/hole.ts` — the well itself (three.js, loaded on its own): the baked model, lantern glows, falling props, the signature coffees, scroll-driven camera
- `sections/hero.ts` — wordmark intro, rabbit parallax, the dive (pinned hero)
- `sections/landings.ts` — deck fan, photo ripple, menu card flips, door, map runner, lazy susan, contacts, footer, chapter nav
- `ui/watch.ts` — live Porto time and open/closed state (every day, 8h30–18h00)
- `ui/magnetic.ts`, `ui/sparkle.ts` — parchment button physics and gold sparkle bursts
- `styles/main.css` — tokens and all component styles

## The rabbit hole's model

The well is modelled and lit in Blender by script, and the light is baked into the model's vertex colours, so a phone only multiplies a texture by a colour.

```bash
npm run atlas      # tools/atlas.py: paints the texture sheet (models-src/atlas.png, src/assets/tex/*.webp, atlas.json)
npm run well       # tools/blender/hole.py: builds, lights and bakes two 18-unit lengths of well, then packs them (src/assets/hole.glb)
python3 tools/images.py   # narrower copies of the photographs + srcset/sizes in index.html
```

`npm run well` needs Blender (5.x) at `/Applications/Blender.app`; it runs headless and takes a few minutes. Add `-- --quick --check some/dir` to the Blender command for fast preview renders of the baked result. `models-src/atlas.json` and `hole.json` are committed because the site imports them; the large intermediates beside them are not.

## Still needed from the client

Confirmation of the Instagram address (`alice_brewland`).
