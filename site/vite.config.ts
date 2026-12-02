import { defineConfig, type Plugin } from 'vite';

// Where the build is going to live. GitHub Pages serves the staging copy at /alice/;
// the café's own host (aliceinbrewland.com) and local dev serve it at the root.
const pages = !!process.env.GITHUB_PAGES;
const SITE_URL = pages ? 'https://miguelmalungo.github.io/alice' : 'https://aliceinbrewland.com';
const PUBLIC_URL = 'https://aliceinbrewland.com';

const decode = (s: string) => s
  .replace(/<[^>]+>/g, '')
  .replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .trim();

const offer = (price: string) => ({ '@type': 'Offer', price: price.replace(/[^\d,]/g, '').replace(',', '.'), priceCurrency: 'EUR' });

/** Reads the menu out of the page itself, so the structured data can't drift from what visitors see. */
function menuSections(html: string) {
  const sections: object[] = [];
  for (const [, body] of html.matchAll(/<section class="mnu__sec[^"]*">([\s\S]*?)<\/section>/g)) {
    const name = decode(body.match(/<h3>([\s\S]*?)<\/h3>/)?.[1] ?? '');
    const items: object[] = [];
    for (const [, li] of body.matchAll(/<li>([\s\S]*?)<\/li>/g)) {
      const row = li.match(/<b>([\s\S]*?)<\/b><i><\/i><em>([^<]*)<\/em>/);        // food and drinks rows
      const sig = li.match(/<b>([^<]*)<em>([^<]*)<\/em><\/b><span>([\s\S]*?)<\/span>/); // signature drinks
      if (row) {
        const desc = li.match(/class=.mnu__desc.>([\s\S]*?)<\/span>/)?.[1];
        items.push({ '@type': 'MenuItem', name: decode(row[1]), ...(desc ? { description: decode(desc) } : {}), offers: offer(row[2]) });
      } else if (sig) {
        items.push({ '@type': 'MenuItem', name: decode(sig[1]), description: decode(sig[3]), offers: offer(sig[2]) });
      }
    }
    if (name && items.length) sections.push({ '@type': 'MenuSection', name, hasMenuItem: items });
  }
  return sections;
}

const structuredData = (html: string) => ({
  '@context': 'https://schema.org',
  '@type': ['Restaurant', 'CafeOrCoffeeShop'],
  '@id': `${PUBLIC_URL}/#restaurant`,
  name: 'Alice in Brewland',
  description: 'Brunch e café de especialidade no Porto, inspirado em Alice no País das Maravilhas.',
  url: `${PUBLIC_URL}/`,
  image: `${PUBLIC_URL}/img/og.jpg`,
  logo: `${PUBLIC_URL}/img/badge.webp`,
  telephone: '+351964141693',
  email: 'cabanasechoupanas@gmail.com',
  address: { '@type': 'PostalAddress', streetAddress: 'Rua do Almada 334', postalCode: '4050-033', addressLocality: 'Porto', addressCountry: 'PT' },
  servesCuisine: ['Brunch', 'Café de especialidade'],
  acceptsReservations: 'https://reserve.dish.co/337798',
  openingHoursSpecification: [{
    '@type': 'OpeningHoursSpecification',
    dayOfWeek: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
    opens: '08:30', closes: '18:00',
  }],
  sameAs: ['https://www.instagram.com/alice_brewland/', 'https://www.tiktok.com/@alice.in.brewland'],
  hasMenu: { '@type': 'Menu', name: 'Menu Alice in Brewland', inLanguage: 'pt-PT', hasMenuSection: menuSections(html) },
});

/** A page for addresses that lead nowhere. Built here because its links depend on where the site is served from. */
const notFound = (base: string) => `<!doctype html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Página não encontrada · Alice in Brewland</title>
<link rel="icon" type="image/png" href="${base}img/favicon.png">
<style>
  @font-face { font-family: "IM Fell English"; src: url("${base}fonts/im-fell-english-400-normal.woff2") format("woff2"); font-display: swap; }
  @font-face { font-family: "Lora"; src: url("${base}fonts/lora-normal.woff2") format("woff2"); font-weight: 400 700; font-display: swap; }
  html, body { height: 100%; margin: 0; }
  body { background: #F8ECE2; color: #3E2A1C; font: 18px/1.6 Lora, Georgia, serif; display: grid; place-items: center; text-align: center; overflow: hidden; }
  main { width: min(100% - 48px, 560px); display: grid; justify-items: center; gap: 14px; }
  .hole { width: min(70vw, 300px); aspect-ratio: 2.3 / 1; border-radius: 50%; margin-top: -30px;
    background: radial-gradient(ellipse at 50% 42%, #150E09 0 40%, #23160d 52%, #3a2617 60%, transparent 70%); }
  img { width: min(44vw, 190px); height: auto; margin-bottom: -64px; position: relative; transform: rotate(-14deg); animation: fall 5s ease-in-out infinite; }
  @keyframes fall { 0%, 100% { transform: translateY(-8px) rotate(-14deg); } 50% { transform: translateY(10px) rotate(-9deg); } }
  h1 { font: 400 clamp(30px, 6vw, 46px)/1.1 "IM Fell English", Georgia, serif; color: #8B5E3C; margin: 8px 0 0; text-wrap: balance; }
  p { margin: 0; max-width: 40ch; }
  a { display: inline-block; margin-top: 10px; padding: 12px 26px; border-radius: 999px; background: #8B5E3C; color: #FBF3E3; text-decoration: none;
    font-family: "IM Fell English", Georgia, serif; font-size: 20px; transition: transform .25s, background .25s; }
  a:hover, a:focus-visible { background: #B3302A; transform: translateY(-2px) rotate(-1deg); }
  a:focus-visible { outline: 2px solid #C4933A; outline-offset: 4px; }
  @media (prefers-reduced-motion: reduce) { img { animation: none; } }
</style>
</head>
<body>
<main>
  <img src="${base}img/rabbit-sm.webp" alt="" width="600" height="810">
  <div class="hole" aria-hidden="true"></div>
  <h1>Este buraco não vai dar a lado nenhum</h1>
  <p>A página que procuravas não existe, ou mudou de toca. O brunch, esse, continua no sítio do costume: Rua do Almada 334, Porto.</p>
  <a href="${base}">Voltar ao início</a>
</main>
</body>
</html>
`;

const seo = (): Plugin => ({
  name: 'site-seo',
  generateBundle() { this.emitFile({ type: 'asset', fileName: '404.html', source: notFound(pages ? '/alice/' : '/') }); },
  transformIndexHtml(html) {
    const ld = JSON.stringify(structuredData(html)).replace(/</g, '\\u003c');
    return html
      .replaceAll('%SITE_URL%', SITE_URL)
      // the staging copy must not compete with the real site in search results
      .replace('<!--robots-->', pages ? '<meta name="robots" content="noindex">' : '')
      .replace('</head>', `  <script type="application/ld+json">${ld}</script>\n</head>`);
  },
});

export default defineConfig({
  base: pages ? '/alice/' : '/',
  plugins: [seo()],
  server: { port: 5173, strictPort: true },
  build: { target: 'es2020', cssMinify: true, rollupOptions: { output: { manualChunks: { three: ['three'], gsap: ['gsap'] } } } },
});
