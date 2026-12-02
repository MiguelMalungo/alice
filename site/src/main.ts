import { gsap, ScrollTrigger, initScroll, scrollTo, stopScroll, startScroll, reducedMotion, lenis } from './scroll';
import { initCursor } from './cursor';
import { initReveals } from './reveal';
import { initMagnetic } from './ui/magnetic';
import { drawTicks, initLiveWatch } from './ui/watch';
import { initTunnel } from './webgl/tunnel';
import { initHero } from './sections/hero';
import { initHistoria, initFrames, initTypeset, initBrunch, initDoor, initMap, initSusan, initContacts, initBottom, initChrome, initStrips, initMenuOverlay, initLantern, initShelf } from './sections/landings';

/* ---------- Preloader: the pocket watch ---------- */
function preload(onAssets: () => void, onCurtain: () => void): Promise<void> {
  const loader = document.getElementById('loader')!;
  if (reducedMotion) { loader.remove(); onAssets(); onCurtain(); return Promise.resolve(); }
  stopScroll();
  const watch = loader.querySelector<SVGElement>('.watch')!;
  drawTicks(watch);
  const hh = watch.querySelector('.watch__hand--h')!, mh = watch.querySelector('.watch__hand--m')!;
  const pct = document.getElementById('loaderPct')!;
  const rabbit = loader.querySelector<HTMLElement>('.loader__rabbit')!;

  const spin = gsap.timeline({ repeat: -1 })
    .to(mh, { rotation: '+=360', duration: 0.9, ease: 'none', svgOrigin: '60 60' }, 0)
    .to(hh, { rotation: '+=30', duration: 0.9, ease: 'none', svgOrigin: '60 60' }, 0);

  const heroImg = document.querySelector<HTMLImageElement>('.rabbit__img')!;
  const assets = Promise.all([
    document.fonts.ready,
    heroImg.complete ? Promise.resolve() : new Promise((r) => { heroImg.onload = heroImg.onerror = () => r(null); }),
  ]);
  // the watch is on screen from the first paint; it owes the visitor about a second of itself, counted from then, not from now
  const minTime = new Promise((r) => setTimeout(r, Math.max(0, 950 - performance.now())));
  const counter = { v: 0 };
  gsap.to(counter, { v: 92, duration: 0.9, ease: 'power2.out', onUpdate: () => { pct.textContent = String(Math.round(counter.v)); } });

  return new Promise<void>((resolve) => {
    let done = false;
    const finish = () => {
      if (done) return; done = true;
      onAssets();                                   // the page's own things are in: now the rabbit hole may load
      gsap.to(counter, { v: 100, duration: 0.2, onUpdate: () => { pct.textContent = String(Math.round(counter.v)); } });
      spin.kill();
      const tl = gsap.timeline({ onComplete: () => { loader.remove(); startScroll(); resolve(); } })
        .to(mh, { rotation: 0, duration: 0.4, ease: 'back.out(2)', svgOrigin: '60 60', modifiers: { rotation: (r) => `${parseFloat(r) % 360}` } }, 0)
        .to(hh, { rotation: 0, duration: 0.4, ease: 'back.out(2)', svgOrigin: '60 60', modifiers: { rotation: (r) => `${parseFloat(r) % 360}` } }, 0);
      // on a slow line the visitor has waited long enough already: no rabbit, just lift the curtain
      const late = performance.now() > 2600;
      if (!late) tl.to(rabbit, { x: 0, rotation: 0, duration: 0.45, ease: 'back.out(1.6)' }, 0).to(rabbit, { x: '120%', duration: 0.4, ease: 'power3.in' }, 0.5);
      const lift = late ? 0.1 : 0.55;
      tl.call(onCurtain, [], lift - 0.05)            // the hero starts its entrance behind the curtain, not after it
        .to(loader, { yPercent: -100, duration: 0.75, ease: 'power4.inOut' }, lift);
    };
    Promise.all([assets, minTime]).then(finish);
    setTimeout(finish, 2400);                       // never hold the page hostage
    loader.addEventListener('click', finish);
  });
}

/* ---------- Boot ---------- */
async function boot() {
  initScroll();
  const hero = initHero();
  initReveals();
  initFrames();
  initTypeset();
  initHistoria();
  initBrunch();
  initDoor();
  initMap();
  initSusan();
  initContacts();
  initBottom();
  initChrome();
  initStrips();
  initLantern();
  initShelf();
  initMenuOverlay();
  initMagnetic();
  initLiveWatch();
  const openHole = initTunnel();
  initCursor();

  // anchor links go through Lenis
  document.querySelectorAll<HTMLAnchorElement>('a[href^="#"]:not([data-menu])').forEach((a) => {
    a.addEventListener('click', (e) => {
      const id = a.getAttribute('href')!;
      if (id === '#') return;
      e.preventDefault();
      scrollTo(id === '#top' ? 0 : id, id === '#top' ? 0 : -20);
    });
  });

  const hash = location.hash;
  const deep = !!hash && hash !== '#top' && !!document.querySelector(hash);
  await preload(
    () => openHole(hero?.quiet ?? Promise.resolve()),
    () => { if (!deep) hero?.play(); },
  );
  ScrollTrigger.refresh();
  lenis?.resize();
  if (deep) {
    hero?.finish();                     // also arms the hero pin, which adds height above the target
    ScrollTrigger.refresh();
    lenis?.resize();
    requestAnimationFrame(() => { scrollTo(hash, -20, true); setTimeout(() => scrollTo(hash, -20, true), 400); });
  }
}

boot();
