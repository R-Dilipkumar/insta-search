(() => {
  const POST_PATH = /^\/(?:[\w.]+\/)?(reels?|p|tv)\/([\w-]+)/;
  const NOT_POST_CODES = new Set(['audio']);
  const INSTAGRAM_HOST = /(^|\.)instagram\.com$/;
  const REDIRECT_PARAMS = ['uddg', 'u', 'url'];

  const parseUrl = (text, base) => {
    try {
      return new URL(text, base);
    } catch {
      return null;
    }
  };

  const instagramUrl = (href) => {
    const url = parseUrl(href, location.href);
    if (!url) return null;
    if (INSTAGRAM_HOST.test(url.hostname)) return url;
    for (const name of REDIRECT_PARAMS) {
      const target = parseUrl(url.searchParams.get(name) ?? '');
      if (target && INSTAGRAM_HOST.test(target.hostname)) return target;
    }
    return null;
  };

  const linkFor = (kind, code) => `https://www.instagram.com/${kind}/${code}/`;

  const canonicalPost = (href) => {
    const match = instagramUrl(href)?.pathname.match(POST_PATH);
    if (!match || NOT_POST_CODES.has(match[2])) return null;
    return { kind: match[1] === 'p' || match[1] === 'tv' ? 'p' : 'reel', code: match[2] };
  };

  const links = window.__igLinks instanceof Set ? window.__igLinks : (window.__igLinks = new Set());
  const state = (window.__igCollectState ??= { idleTicks: 0 });

  const collect = (rootSelector = 'main') => {
    const root = document.querySelector(rootSelector) || document;
    const before = links.size;
    for (const anchor of root.querySelectorAll('a[href]')) {
      const post = canonicalPost(anchor.href);
      if (post && !links.has(linkFor('reel', post.code)) && !links.has(linkFor('p', post.code))) {
        links.add(linkFor(post.kind, post.code));
      }
    }
    return links.size - before;
  };

  const report = (reason, maxLinks) => ({ reason, found: links.size, links: [...links].slice(0, maxLinks) });

  // Instagram unmounts grid rows that leave the screen, so links are kept across ticks and the page moves one screen at a time.
  const scroll = async ({ maxLinks = 20, tickMs = 1500, idleTicksToStop = 5, maxSeconds = 30, rootSelector = 'main' } = {}) => {
    // Each call ends within maxSeconds because Claude in Chrome's JavaScript tool gives up at 45 s.
    const deadline = Date.now() + maxSeconds * 1000;
    if (collect(rootSelector) > 0) state.idleTicks = 0;
    for (;;) {
      if (links.size >= maxLinks) return report('max_links', maxLinks);
      if (state.idleTicks >= idleTicksToStop) return report('no_new_links', maxLinks);
      if (Date.now() + tickMs > deadline) return report('time', maxLinks);
      window.scrollBy(0, Math.round(window.innerHeight * 0.9));
      await new Promise((resolve) => setTimeout(resolve, tickMs));
      state.idleTicks = collect(rootSelector) > 0 ? 0 : state.idleTicks + 1;
    }
  };

  window.__igCollect = {
    collect: (rootSelector) => {
      collect(rootSelector);
      return [...links];
    },
    scroll,
    links: () => [...links],
    reset: () => {
      links.clear();
      state.idleTicks = 0;
    },
  };

  collect();
  return { ready: true, found: links.size };
})();
