import { gsap, reducedMotion } from '../scroll';

/**
 * The rabbit hole's front door. This file is small and loads with the page: it sets the whispers scrolling,
 * decides whether this device gets the drawn well at all, and returns the function that fetches it.
 * The well itself (three.js, the model, the textures) lives in hole.ts and only arrives when asked for.
 */
export function initTunnel(): (quiet: Promise<unknown>) => void {
  const canvas = document.getElementById('tunnel') as HTMLCanvasElement;
  const falls = Array.from(document.querySelectorAll<HTMLElement>('.fall'));

  // whispers inside the fall
  if (!reducedMotion) falls.forEach((f) => {
    const w = f.querySelector('.fall__whisper');
    if (!w) return;
    // one timeline, so the words are right wherever the page lands (two separate tweens lost them after a jump)
    gsap.timeline({ scrollTrigger: { trigger: f, start: 'top 20%', end: 'bottom 70%', scrub: true } })
      .fromTo(w, { opacity: 0, y: 30 }, { opacity: 1, y: 0, ease: 'none', duration: 0.4 })
      .to(w, { opacity: 0, y: -30, ease: 'none', duration: 0.4 }, 0.6);
  });

  const nav = navigator as Navigator & { deviceMemory?: number; connection?: { saveData?: boolean; effectiveType?: string } };
  const cores = nav.hardwareConcurrency || 8, memory = nav.deviceMemory || 8;
  const saver = nav.connection?.saveData === true || /(^|-)2g$/.test(nav.connection?.effectiveType || '');
  const webgl = (() => {
    try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
  })();
  if (reducedMotion || saver || !webgl || cores < 4 || memory < 2) {
    document.body.classList.add('no-webgl');
    return () => {};
  }
  // little memory: the same well with a nearer horizon and fewer pixels. Little memory or a slow line: smaller textures.
  const lite = memory < 4;
  const smallTextures = lite || nav.connection?.effectiveType === '3g';

  // `quiet`: when the page's own entrance is over. The files are fetched at once; the graphics card is only
  // put to work (shaders, textures: a few hundred milliseconds on a phone) once nothing else is animating.
  let started = false;
  return (quiet) => {
    if (started) return; started = true;
    import('./hole')
      .then((m) => m.startHole(canvas, falls, lite, smallTextures, quiet))
      .catch((err) => { console.warn('rabbit hole:', err); document.body.classList.add('no-webgl'); });
  };
}
