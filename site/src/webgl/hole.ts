import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { gsap, ScrollTrigger, isTouch } from '../scroll';
import well from '../../models-src/hole.json';
import atlasMap from '../../models-src/atlas.json';
// imported, not fetched by name: the build names each file after its contents, so a new model never meets an old texture
import holeUrl from '../assets/hole.glb?url';
import atlasUrl from '../assets/tex/atlas.webp?url';
import atlasSmallUrl from '../assets/tex/atlas-1k.webp?url';
import earthUrl from '../assets/tex/earth.webp?url';
import earthSmallUrl from '../assets/tex/earth-512.webp?url';

/**
 * The rabbit hole, drawn. A well lined with bookshelves, cupboards, jars of marmalade, pictures and lanterns,
 * modelled and lit in Blender (tools/blender/hole.py): the light is baked into the model's vertex colours, so
 * the phone only multiplies a texture by a colour. Two 18-unit lengths are stacked a/b/a/b for as far as the
 * page scrolls, each turned a different way; only the few nearest the camera are ever drawn.
 *
 * This file carries three.js and is loaded on its own, after the page is up (see tunnel.ts).
 */

const H = well.height;            // one length of the well
const LENGTH = 360;               // how far the page's whole scroll takes the camera
const CLEAR = 3.0;                // nothing floats further from the axis than this: beyond it are shelves and lanterns

type Region = { u0: number; v0: number; u1: number; v1: number };
/** A tile of the atlas, in the texture's own coordinates (v runs down, as glTF has it). */
const region = (name: string): Region => {
  const [u0, v0, u1, v1] = (atlasMap as unknown as Record<string, number[]>)[name];
  return { u0, v0: 1 - v1, u1, v1: 1 - v0 };
};

/** Paint a whole piece one colour: its UVs go to a white patch of the atlas, the colour into the vertices. */
function solid(geo: THREE.BufferGeometry, hex: string) {
  const c = new THREE.Color(hex), n = geo.attributes.position.count;
  const col = new Float32Array(n * 3), uv = new Float32Array(n * 2);
  const w = region('c_white'), u = (w.u0 + w.u1) / 2, v = (w.v0 + w.v1) / 2;
  for (let i = 0; i < n; i++) { col.set([c.r, c.g, c.b], i * 3); uv.set([u, v], i * 2); }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}
/** Lay a tile of the atlas over a piece, using the piece's own 0..1 UVs. */
function mapped(geo: THREE.BufferGeometry, name: string, repeatU = 1) {
  const r = region(name), uv = geo.attributes.uv as THREE.BufferAttribute, n = uv.count;
  for (let i = 0; i < n; i++) {
    const u = (uv.getX(i) * repeatU) % 1.0001, v = uv.getY(i);
    uv.setXY(i, r.u0 + u * (r.u1 - r.u0), r.v0 + (1 - v) * (r.v1 - r.v0));
  }
  geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  return geo;
}
const at = (geo: THREE.BufferGeometry, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) =>
  geo.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(1, 1, 1)));
const merge = (parts: THREE.BufferGeometry[]) => { const g = mergeGeometries(parts, false)!; parts.forEach((p) => p.dispose()); return g; };

/** The things that fall with you. One geometry each, all drawn with the same atlas material. */
function buildProps() {
  const lathe = (pts: [number, number][], seg: number) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
  const cupPts: [number, number][] = [];
  for (let i = 0; i <= 8; i++) { const t = i / 8; cupPts.push([0.28 + t * 0.28 + Math.sin(t * 2.6) * 0.06, t * 0.55]); }
  const teacup = merge([
    mapped(lathe(cupPts, 18), 'band_hearts'),
    solid(at(new THREE.CylinderGeometry(0.75, 0.6, 0.05, 20), 0, -0.02), '#f1e9da'),
    solid(at(new THREE.TorusGeometry(0.17, 0.04, 6, 12, Math.PI * 1.3), 0.56, 0.3, 0, 0, 0, -Math.PI * 0.35), '#f1e9da'),
    solid(at(new THREE.TorusGeometry(0.56, 0.016, 5, 24), 0, 0.55, 0, Math.PI / 2), '#d9ab4e'),
    solid(at(new THREE.CircleGeometry(0.52, 18), 0, 0.46, 0, -Math.PI / 2), '#5a3216'),
  ]);
  const watch = merge([
    solid(at(new THREE.CylinderGeometry(0.5, 0.5, 0.12, 26), 0, 0, 0, Math.PI / 2), '#d9ab4e'),
    mapped(at(new THREE.CircleGeometry(0.44, 26), 0, 0, 0.062), 'clock2'),
    solid(at(new THREE.CylinderGeometry(0.06, 0.07, 0.12, 8), 0, 0.55), '#d9ab4e'),
    solid(at(new THREE.TorusGeometry(0.1, 0.028, 5, 12), 0, 0.7), '#d9ab4e'),
  ]);
  const key = merge([
    solid(new THREE.TorusGeometry(0.22, 0.05, 6, 16), '#e0b95c'),
    solid(at(new THREE.CylinderGeometry(0.05, 0.05, 0.9, 8), 0, -0.62), '#e0b95c'),
    solid(at(new THREE.BoxGeometry(0.22, 0.14, 0.06), 0.12, -0.98), '#e0b95c'),
    solid(at(new THREE.BoxGeometry(0.16, 0.1, 0.06), 0.1, -0.82), '#e0b95c'),
  ]);
  const cards = [0, 1, 2, 3].map((i) => merge([
    mapped(new THREE.PlaneGeometry(0.64, 0.9), `card${i}`),
    mapped(at(new THREE.PlaneGeometry(0.64, 0.9), 0, 0, -0.004, 0, Math.PI), 'card_back'),
  ]));
  const bean = solid(new THREE.SphereGeometry(0.16, 10, 8).scale(1, 0.65, 1.5), '#4a2a12');
  const hat = merge([
    solid(lathe([[0, 0], [0.66, 0], [0.68, 0.04], [0.42, 0.05], [0.42, 0.24]], 18), '#262220'),
    solid(lathe([[0.425, 0.06], [0.425, 0.24]], 18), '#7a1f1b'),
    solid(lathe([[0.42, 0.24], [0.4, 0.86], [0.45, 0.9], [0, 0.9]], 18), '#262220'),
    mapped(at(new THREE.PlaneGeometry(0.3, 0.38), 0.2, 0.36, 0.44, 0.1, 0.2, -0.25), 'label_hat'),
  ]);
  const bottle = merge([
    solid(lathe([[0, 0], [0.2, 0], [0.22, 0.06], [0.22, 0.6], [0.09, 0.82], [0.08, 1.05], [0.1, 1.08]], 12), '#4e7a4a'),
    solid(lathe([[0.075, 1.06], [0.075, 1.16], [0, 1.17]], 8), '#b58c5a'),
    mapped(at(new THREE.PlaneGeometry(0.46, 0.23), 0.12, 0.42, 0.235, 0, 0.2, -0.12), 'label_drink'),
  ]);
  return [teacup, watch, key, cards[0], teacup, bean, hat, cards[1], watch, bottle, bean, cards[2], teacup, key, cards[3]];
}

/** A soft halo on every lantern and candle of one length of the well: quads that always face the camera. */
function buildGlow(lamps: number[][], candles: number[][]) {
  const all = [...lamps.map((p) => ({ p, size: 1.45 })), ...candles.map((p) => ({ p, size: 0.6 }))];
  const n = all.length;
  const pos = new Float32Array(n * 12), corner = new Float32Array(n * 8), size = new Float32Array(n * 4), phase = new Float32Array(n * 4);
  const index: number[] = [];
  const quad = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  all.forEach(({ p, size: s }, i) => {
    const ph = Math.random() * 6.28;
    for (let k = 0; k < 4; k++) {
      pos.set(p, (i * 4 + k) * 3); corner.set(quad[k], (i * 4 + k) * 2); size[i * 4 + k] = s; phase[i * 4 + k] = ph;
    }
    index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('corner', new THREE.BufferAttribute(corner, 2));
  g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  g.setAttribute('aPhase', new THREE.BufferAttribute(phase, 1));
  g.setIndex(index);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, -H / 2), H);
  return g;
}

const glowVert = /* glsl */`
  attribute vec2 corner; attribute float aSize; attribute float aPhase;
  uniform float uTime; uniform float uFog;
  varying vec2 vC; varying float vK;
  void main(){
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    float flick = 0.88 + 0.12 * sin(uTime * 6.3 + aPhase) * sin(uTime * 2.7 + aPhase * 1.7);   // a flame is never still
    mv.xy += corner * aSize * (0.92 + 0.08 * flick);
    mv.z += 0.45;                                    // a little towards the eye, so the glow lies over its own lamp
    gl_Position = projectionMatrix * mv;
    float d = -mv.z;
    vC = corner;
    vK = flick * exp(-d * d * uFog * uFog) * smoothstep(0.3, 2.0, d);
  }`;
const glowFrag = /* glsl */`
  precision mediump float;
  uniform vec3 uColor;
  varying vec2 vC; varying float vK;
  void main(){
    float r2 = dot(vC, vC);
    float a = (exp(-r2 * 5.5) * 0.42 + exp(-r2 * 34.0) * 0.6) * smoothstep(1.0, 0.6, r2);
    gl_FragColor = vec4(uColor * a * vK, 1.0);
    #include <colorspace_fragment>
  }`;

/**
 * A cut-out photograph given a body. The flat card is swollen wherever the picture is opaque, row by row, as if each
 * row were a slice of something round (a glass, a cup): a relief. Seen from the front it is the same photograph;
 * turned a little, the near side comes forward and the far side falls away, and it reads as an object.
 */
function relief(img: CanvasImageSource, w: number, h: number) {
  const C = 40, R = 56, W = 96;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = R;
  const cx = cv.getContext('2d', { willReadFrequently: true })!;
  cx.drawImage(img, 0, 0, W, R);
  const px = cx.getImageData(0, 0, W, R).data;
  const ext: [number, number][] = [];                       // per row: where the picture starts and ends, 0..1
  for (let y = 0; y < R; y++) {
    let l = -1, r = -1;
    for (let x = 0; x < W; x++) if (px[(y * W + x) * 4 + 3] > 48) { if (l < 0) l = x; r = x + 1; }
    ext.push(l < 0 ? [0.5, 0.5] : [l / W, r / W]);
  }
  const at = (y: number) => ext[Math.max(0, Math.min(R - 1, y))];
  const geo = new THREE.PlaneGeometry(w, h, C, R - 1);
  const pos = geo.attributes.position as THREE.BufferAttribute;
  for (let iy = 0; iy < R; iy++) {
    // a little smoothing down the rows, so a straw or a spoon does not make a ridge
    const l = (at(iy - 1)[0] + at(iy)[0] * 2 + at(iy + 1)[0]) / 4, r = (at(iy - 1)[1] + at(iy)[1] * 2 + at(iy + 1)[1]) / 4;
    const half = (r - l) / 2, mid = (l + r) / 2;
    const depth = Math.min(half * w, h * 0.2) * 0.85;       // about as deep as it is wide, within reason
    for (let ix = 0; ix <= C; ix++) {
      const t = half > 0.02 ? (ix / C - mid) / half : 2;
      pos.setZ(iy * (C + 1) + ix, Math.abs(t) < 1 ? Math.pow(1 - t * t, 0.7) * depth : 0);
    }
  }
  return geo;
}

async function loadTexture(url: string, repeat: boolean) {
  let tex: THREE.Texture;
  if ('createImageBitmap' in window) {              // decoded off the main thread
    const blob = await (await fetch(url)).blob();
    tex = new THREE.Texture(await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }) as unknown as HTMLImageElement);
  } else {
    tex = await new THREE.TextureLoader().loadAsync(url);
  }
  tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false;
  if (repeat) tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.needsUpdate = true;
  return tex;
}

export async function startHole(canvas: HTMLCanvasElement, falls: HTMLElement[], lite: boolean, smallTextures: boolean, quiet: Promise<unknown>) {
  const base = import.meta.env.BASE_URL;
  const hero = document.getElementById('hero')!;
  // the files first: fetching and unpacking them costs the page nothing it can feel
  const gltfLoader = new GLTFLoader(); gltfLoader.setMeshoptDecoder(MeshoptDecoder);
  const files = Promise.all([
    gltfLoader.loadAsync(holeUrl),
    loadTexture(smallTextures ? atlasSmallUrl : atlasUrl, false),
    loadTexture(smallTextures ? earthSmallUrl : earthUrl, true),
  ]);
  files.catch(() => {});                                     // reported where it is awaited, below
  await quiet;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: devicePixelRatio < 1.75, powerPreference: 'high-performance', alpha: false, stencil: false });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  let dpr = Math.min(devicePixelRatio, lite ? 1.5 : 2);
  const view = { w: 0, h: 0 };
  const fogColor = new THREE.Color('#120b07');
  const scene = new THREE.Scene();
  scene.background = fogColor;
  const fog = new THREE.FogExp2(fogColor.getHex(), lite ? 0.036 : 0.03);
  scene.fog = fog;
  const camera = new THREE.PerspectiveCamera(72, 1, 0.1, lite ? 62 : 76);
  const fit = () => {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    if (w === view.w && h === view.h) return;
    view.w = w; view.h = h;
    renderer.setPixelRatio(dpr); renderer.setSize(w, h, false);
    const aspect = w / h;
    camera.aspect = aspect;
    camera.fov = aspect >= 1 ? 72 : 72 + 24 * Math.min(1, (1 - aspect) / 0.54);      // a tall phone looks through a wider lens
    camera.updateProjectionMatrix();
  };
  fit();

  // ---- the well
  const aniso = Math.min(lite ? 2 : 4, renderer.capabilities.getMaxAnisotropy());
  const [gltf, atlas, earth] = await files;
  atlas.anisotropy = earth.anisotropy = aniso;
  const gain = { value: well.range };            // the bake stores sqrt(light / range)
  const baked = (map: THREE.Texture) => {
    const m = new THREE.MeshBasicMaterial({ map, vertexColors: true, side: THREE.DoubleSide });
    m.onBeforeCompile = (shader) => {
      shader.uniforms.uGain = gain;
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uGain;')
        .replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb * vColor.rgb * uGain;');
    };
    return m;
  };
  const caseMat = baked(atlas), wallMat = baked(earth);
  const glowMat = new THREE.ShaderMaterial({
    vertexShader: glowVert, fragmentShader: glowFrag, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uFog: { value: fog.density }, uColor: { value: new THREE.Color(1.0, 0.56, 0.22) } },
  });
  const variant = (id: 'a' | 'b') => {
    const g = new THREE.Group();
    const upright = new THREE.Group(); upright.rotation.x = Math.PI / 2;        // the model's up is the well's axis: lay it along z
    for (const [name, mat] of [[`case_${id}`, caseMat], [`wall_${id}`, wallMat]] as const) {
      const node = gltf.scene.getObjectByName(name);
      if (!node) throw new Error(`hole.glb: ${name} is missing`);
      node.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).material = mat; });
      upright.add(node);
    }
    const glow = new THREE.Mesh(buildGlow(well.lamps[id], well.candles[id]), glowMat);
    glow.renderOrder = 1; glow.frustumCulled = false;
    g.add(upright, glow);
    return g;
  };
  const va = variant('a'), vb = variant('b');
  type Slot = { g: THREE.Group; a: THREE.Object3D; b: THREE.Object3D; m: number };
  const slots: Slot[] = [];
  for (let i = 0; i < (lite ? 3 : 4); i++) {
    const g = new THREE.Group(), a = i ? va.clone(true) : va, b = i ? vb.clone(true) : vb;
    g.add(a, b); scene.add(g);
    slots.push({ g, a, b, m: -1 });
  }
  const turn = (m: number) => ((m * 5 + (m >> 1) * 2) % 6) * (Math.PI / 3);    // each length sits a different way round
  const placeSlots = (z: number) => {
    const first = Math.max(0, Math.floor(-z / H));
    slots.forEach((s, i) => {
      const m = first + i;
      if (s.m === m) return;
      s.m = m; s.g.position.z = -m * H; s.g.rotation.z = turn(m);
      s.a.visible = (m & 1) === 0; s.b.visible = !s.a.visible;
    });
  };

  // ---- the things that fall with you
  scene.add(new THREE.HemisphereLight('#ffe6bf', '#3b2414', 1.9));
  const sun = new THREE.DirectionalLight('#ffd49a', 1.5); sun.position.set(0.5, 1, 2); scene.add(sun);
  const propMat = new THREE.MeshLambertMaterial({ map: atlas, vertexColors: true, side: THREE.DoubleSide });
  const rng = (a: number, b: number) => a + Math.random() * (b - a);
  type Drift = { mesh: THREE.Mesh; rot: THREE.Vector3; bob: number; phase: number; r: number; a: number };
  const drifts: Drift[] = [];
  const kinds = buildProps();
  const count = lite ? 34 : innerWidth < 768 ? 44 : 70;
  for (let i = 0; i < count; i++) {
    const mesh = new THREE.Mesh(kinds[i % kinds.length], propMat);
    const a = rng(0, Math.PI * 2), r = rng(1.0, CLEAR);
    mesh.scale.setScalar(rng(0.6, 1.15));
    mesh.position.set(Math.cos(a) * r, Math.sin(a) * r, -rng(8, LENGTH - 10));
    mesh.rotation.set(rng(0, 6), rng(0, 6), rng(0, 6));
    scene.add(mesh);
    drifts.push({ mesh, rot: new THREE.Vector3(rng(-0.4, 0.4), rng(-0.4, 0.4), rng(-0.3, 0.3)), bob: rng(0.1, 0.35), phase: rng(0, 6), r, a });
  }

  // ---- the signature coffees: studio cut-outs on camera-facing cards. Every fall window gets the full set once,
  // laid out along the stretch of well that window scrolls through, plus the "Coffee Lovers" badge turning as a coin.
  const cutouts = [
    { file: 'oporto-latte', w: 610, h: 1024, size: 2.5 },
    { file: 'cappuccino-alice', w: 1024, h: 949, size: 2.2 },
    { file: 'alice-latte', w: 895, h: 1024, size: 2.4 },
    { file: 'iced-alice-caramelo', w: 896, h: 1024, size: 2.4 },
    { file: 'iced-matcha-strawberry', w: 751, h: 1024, size: 2.4 },
    { file: 'iced-matcha-mango', w: 658, h: 1024, size: 2.4 },
  ];
  type Board = { mesh: THREE.Mesh; phase: number; sway: number; tilt: number; fall: number; slot: number; a: number; r: number; coin: boolean; cut: number };
  const billboards: Board[] = [];
  const texLoader = new THREE.TextureLoader();
  const cutMat = (file: string, loaded?: (img: CanvasImageSource) => void) => {
    const tex = texLoader.load(`${base}img/${file}.webp`, (t) => loaded?.(t.image as CanvasImageSource));
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = aniso;
    return new THREE.MeshBasicMaterial({ map: tex, color: '#fff3e0', transparent: true, alphaTest: 0.08, side: THREE.DoubleSide, depthWrite: false });
  };
  // each coffee starts as a flat card and gets its body once its photograph has arrived
  const cutMats = cutouts.map((c, ci) => cutMat('cut/' + c.file, (img) => {
    const body = relief(img, c.size * (c.w / c.h), c.size);
    for (const b of billboards) if (b.cut === ci) { b.mesh.geometry.dispose(); b.mesh.geometry = body; }
  }));
  const coinMat = cutMat('badge');
  falls.forEach((_, fi) => {
    const orders = [[0, 3, 1, 4, 2, 5], [4, 1, 5, 0, 3, 2]];        // a different order and side for each fall
    orders[fi % orders.length].forEach((ci, slot) => {
      const c = cutouts[ci];
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(c.size * (c.w / c.h), c.size), cutMats[ci]);
      mesh.renderOrder = 2; scene.add(mesh);
      billboards.push({ mesh, phase: rng(0, 6), sway: rng(0.04, 0.1), tilt: rng(0.08, 0.16) * (slot % 2 ? 1 : -1), fall: fi, slot,
        a: (slot / (cutouts.length + 1)) * Math.PI * 2 + fi * 1.1 + rng(-0.25, 0.25), r: rng(1.5, 2.4), coin: false, cut: ci });
    });
    const coin = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.7 * (428 / 512)), coinMat);
    coin.renderOrder = 2; scene.add(coin);
    billboards.push({ mesh: coin, phase: rng(0, 6), sway: 0, tilt: 0, fall: fi, slot: cutouts.length,
      a: (cutouts.length / (cutouts.length + 1)) * Math.PI * 2 + fi * 1.1, r: rng(1.3, 2.0), coin: true, cut: -1 });
  });
  // where along the well each fall window looks: camera z at a given scroll position
  const zAtScroll = (y: number) => -(y / Math.max(ScrollTrigger.maxScroll(window), 1)) * (LENGTH - 20);
  const layoutBillboards = () => {
    falls.forEach((f, fi) => {
      const top = f.offsetTop, bottom = top + f.offsetHeight;
      const zFrom = zAtScroll(top - innerHeight * 0.2) - 7;      // just ahead of the camera as the window opens
      let zTo = zAtScroll(bottom - innerHeight * 0.7) - 5;       // still ahead of it as the window closes
      const mine = billboards.filter((b) => b.fall === fi);
      const minSpan = 6 * mine.length;                            // on phones the window covers a short stretch: keep them apart
      if (zFrom - zTo < minSpan) zTo = zFrom - minSpan;
      mine.forEach((b) => {
        const t = (b.slot + 0.5) / mine.length;
        const r = innerWidth < 768 ? Math.min(b.r, 1.9) : b.r;   // and closer to the axis, so a narrow view keeps them in frame
        b.mesh.position.set(Math.cos(b.a) * r, Math.sin(b.a) * r, zFrom + (zTo - zFrom) * t);
      });
    });
  };
  ScrollTrigger.addEventListener('refresh', layoutBillboards);
  layoutBillboards();

  // ---- gold motes
  const N = lite ? 300 : innerWidth < 768 ? 500 : 900;
  const arr = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) { const a = rng(0, 6.3), r = rng(0.4, CLEAR + 0.6); arr.set([Math.cos(a) * r, Math.sin(a) * r, -rng(0, LENGTH)], i * 3); }
  const moteGeo = new THREE.BufferGeometry(); moteGeo.setAttribute('position', new THREE.BufferAttribute(arr, 3));
  moteGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, -LENGTH / 2), LENGTH);
  const speck = document.createElement('canvas'); speck.width = speck.height = 32;      // a soft round speck, not a square
  const sx = speck.getContext('2d')!, sg = sx.createRadialGradient(16, 16, 0, 16, 16, 16);
  sg.addColorStop(0, 'rgba(255,255,255,1)'); sg.addColorStop(0.35, 'rgba(255,255,255,.55)'); sg.addColorStop(1, 'rgba(255,255,255,0)');
  sx.fillStyle = sg; sx.fillRect(0, 0, 32, 32);
  const motes = new THREE.Points(moteGeo, new THREE.PointsMaterial({ color: '#ffd27a', map: new THREE.CanvasTexture(speck), size: 0.09, transparent: true, opacity: 0.9, sizeAttenuation: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  motes.renderOrder = 3;
  scene.add(motes);

  // ---- scroll drives the fall
  const cam = { z: 0 };
  ScrollTrigger.create({
    trigger: document.documentElement, start: 0, end: () => ScrollTrigger.maxScroll(window),
    onUpdate: (self) => { cam.z = -self.progress * (LENGTH - 20); },
  });
  cam.z = zAtScroll(scrollY);
  camera.position.z = cam.z;

  // draw only while the well can be seen: through a fall window, or once the hero's dive has opened the ground
  const seen = new Set<Element>();
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) seen.add(e.target); else seen.delete(e.target); });
  }, { threshold: 0 });
  falls.forEach((f) => io.observe(f));
  io.observe(hero);
  const showing = () => {
    if (document.hidden || lost) return false;
    for (const el of seen) if (el !== hero || hero.dataset.dive === '1') return true;
    return false;
  };

  let lost = false;
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; document.body.classList.add('no-webgl'); });

  let last = 0, slow = 0, counted = 0, time = 0, warm = 0, strikes = 0;
  const frame = () => {
    if (!showing()) { last = 0; return; }
    const now = performance.now();
    const dt = last ? Math.min((now - last) / 1000, 0.05) : 1 / 60;
    // if the phone can't keep up, draw fewer pixels rather than drop frames
    // (the first second after a window opens is not judged: shaders and textures are still settling)
    if (!last) warm = 0;
    else if (now - last < 100 && ++warm > 60) {
      slow += now - last; counted++;
      if (counted >= 40) {
        strikes = slow / counted > 22 ? strikes + 1 : 0;
        if (strikes >= 2 && dpr > 1) { dpr = Math.max(1, dpr - 0.25); view.w = 0; fit(); strikes = 0; }
        slow = 0; counted = 0;
      }
    }
    last = now; time += dt;

    camera.position.z += (cam.z - camera.position.z) * (1 - Math.pow(0.92, dt * 60));   // glide after the scroll
    camera.position.x = Math.sin(time * 0.4) * 0.22;
    camera.position.y = Math.cos(time * 0.33) * 0.18;
    camera.rotation.z = Math.sin(camera.position.z * 0.03) * 0.12 + Math.sin(time * 0.11) * 0.03;
    placeSlots(camera.position.z + 1);
    glowMat.uniforms.uTime.value = time;
    for (const d of drifts) {
      const m = d.mesh;
      if (Math.abs(m.position.z - camera.position.z) > 80) continue;
      m.rotation.x += d.rot.x * dt; m.rotation.y += d.rot.y * dt; m.rotation.z += d.rot.z * dt;
      m.position.x = Math.cos(d.a + time * 0.05) * d.r;
      m.position.y = Math.sin(d.a + time * 0.05) * d.r + Math.sin(time * 0.8 + d.phase) * d.bob;
    }
    for (const b of billboards) {
      b.mesh.quaternion.copy(camera.quaternion);                   // face the camera...
      if (b.coin) b.mesh.rotateY(time * 1.1 + b.phase);             // ...except the coin, which keeps turning
      else {
        b.mesh.rotateY(b.tilt + Math.sin(time * 0.55 + b.phase) * 0.36);  // ...turning a little from side to side: it has a body
        b.mesh.rotateX(Math.sin(time * 0.4 + b.phase * 1.3) * 0.1);
        b.mesh.rotateZ(Math.sin(time * 0.7 + b.phase) * b.sway);           // and hangs and sways a little
      }
    }
    motes.rotation.z = time * 0.02;
    renderer.render(scene, camera);
  };
  gsap.ticker.add(frame);

  // a phone's address bar sliding away is not a resize worth rebuilding the picture for
  let resizeT = 0, lastW = innerWidth;
  addEventListener('resize', () => {
    if (isTouch && innerWidth === lastW) return;
    lastW = innerWidth;
    clearTimeout(resizeT); resizeT = window.setTimeout(fit, 120);
  });
  addEventListener('orientationchange', () => { lastW = -1; });

  // get the shaders and textures onto the card before the first window opens, then let the well show
  placeSlots(camera.position.z + 1);
  renderer.compile(scene, camera);
  renderer.render(scene, camera);
  document.body.classList.add('has-tunnel');
}
