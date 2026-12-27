/**
 * 통키 쿠팡 앱 직행 중계기 (Cloudflare Worker · 무료 플랜)
 * 배포 주소: https://coupang.tongki-go.workers.dev/
 *
 * - GET /      : link.coupang.com 쿠팡 파트너스 링크를 안드로이드 UA로 요청해
 *                쿠팡 서버가 매번 새로 발급하는 traceid · mcid · itime · wPcid ·
 *                lptag=AF6915822 가 담긴 coupang:// 딥링크(appScheme)를 뽑아내고,
 *                페이지가 뜨자마자 쿠팡 앱으로 바로 보낸다. (300ms 웹 자동 폴백 없음)
 * - GET /debug : 파싱 결과만 짧은 JSON으로 돌려준다. (과다 호출 금지 · 확인용)
 */

const AFFILIATE_URL = 'https://link.coupang.com/a/i2Ad2dkV3s';
const ANDROID_UA =
  'Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const LPTAG = 'AF6915822';

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.pathname === '/debug') return handleDebug();
    return handleOpen();
  },
};

async function fetchCoupang() {
  const res = await fetch(AFFILIATE_URL, {
    headers: {
      'User-Agent': ANDROID_UA,
      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
      'Accept-Language': 'ko-KR,ko;q=0.9',
    },
    redirect: 'follow',
  });
  const html = await res.text();
  const parsed = parseCoupangHtml(html);
  return { status: res.status, html, ...parsed };
}

function decodeHex(s) {
  return s.replace(/\\x([0-9a-fA-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
}

function cleanUrl(s) {
  return decodeHex(s).replace(/&amp;/g, '&').trim();
}

function parseCoupangHtml(html) {
  const appMatch = html.match(/var\s+appScheme\s*=\s*'([^']+)'/);
  const webMatch = html.match(/redirectWebUrl\s*=\s*'([^']+)'/);
  const appScheme = appMatch ? cleanUrl(appMatch[1]) : '';
  const webUrl = webMatch ? cleanUrl(webMatch[1]) : '';

  const lptagMatch = appScheme.match(/[?&]lptag=([^&#]+)/i);
  const lptag = lptagMatch ? decodeURIComponent(lptagMatch[1]) : '';

  const validApp =
    appScheme.startsWith('coupang://') && appScheme.includes(LPTAG) ? appScheme : '';

  return {
    appScheme: validApp,
    rawScheme: appScheme,
    webUrl: /^https?:\/\//i.test(webUrl) ? webUrl : '',
    lptag,
    hasTraceId: /[?&]traceid=/i.test(appScheme),
    hasMcid: /[?&]mcid=/i.test(appScheme),
    hasItime: /[?&]itime=/i.test(appScheme),
    hasWpcid: /[?&]wPcid=/i.test(appScheme) || /[?&]wpcid=/i.test(appScheme),
  };
}

async function handleDebug() {
  try {
    const r = await fetchCoupang();
    const body = {
      ok: Boolean(r.appScheme) && r.status >= 200 && r.status < 400,
      status: r.status,
      hasAppScheme: Boolean(r.appScheme),
      schemePrefix: r.appScheme ? r.appScheme.slice(0, 10) : (r.rawScheme ? r.rawScheme.slice(0, 10) : ''),
      hasLptag: Boolean(r.lptag),
      lptag: r.lptag,
      hasTraceId: r.hasTraceId,
      hasMcid: r.hasMcid,
      hasItime: r.hasItime,
      hasWpcid: r.hasWpcid,
    };
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store, no-cache, must-revalidate',
      },
    });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: String(e && e.message ? e.message : e) }), {
      status: 200,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store, no-cache, must-revalidate',
      },
    });
  }
}

function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function escJson(s) {
  return JSON.stringify(String(s))
    .replace(/</g, '\\u003c')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029');
}

function renderPage(appScheme, webUrl) {
  const appAttr = escHtml(appScheme);
  const webAttr = escHtml(webUrl || AFFILIATE_URL);
  const appJson = escJson(appScheme);
  const isFallback = !appScheme;

  return `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#e52528">
<title>${isFallback ? '쿠팡 열기' : '쿠팡 앱 여는 중…'}</title>
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body { margin: 0; padding: 0; background: #fff; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", Roboto, sans-serif;
    color: #17181c; min-height: 100vh; min-height: 100dvh;
    display: flex; align-items: center; justify-content: center;
    padding: 24px 22px calc(24px + env(safe-area-inset-bottom));
  }
  .wrap { width: 100%; max-width: 400px; text-align: center; }
  .spinner {
    width: 46px; height: 46px; margin: 0 auto 20px; border-radius: 50%;
    border: 4px solid #f3d6d6; border-top-color: #e52528;
    animation: spin .8s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }
  h1 { margin: 0 0 8px; font-size: 22px; font-weight: 800; letter-spacing: -0.02em; }
  p.sub { margin: 0 0 26px; font-size: 14.5px; color: #6b7078; }
  .btn {
    display: flex; align-items: center; justify-content: center; gap: 8px;
    width: 100%; min-height: 58px; padding: 14px 16px; border-radius: 16px;
    background: #e52528; color: #fff; text-decoration: none;
    font-size: 18px; font-weight: 800; letter-spacing: -0.01em;
    box-shadow: 0 6px 16px rgba(229, 37, 40, 0.24);
  }
  .btn:active { transform: scale(0.985); filter: brightness(0.95); }
  .weblink { display: inline-block; margin-top: 20px; font-size: 13px; color: #6b7078; text-decoration: underline; text-underline-offset: 3px; }
  footer { margin-top: 34px; font-size: 11px; line-height: 1.55; color: #9096a0; word-break: keep-all; }
  @media (prefers-reduced-motion: reduce) { .spinner { animation: none; } }
</style>
</head>
<body>
  <main class="wrap">
    ${isFallback ? '' : '<div class="spinner" aria-hidden="true"></div>'}
    <h1>${isFallback ? '쿠팡 열기' : '쿠팡 앱 여는 중…'}</h1>
    <p class="sub">${isFallback ? '아래 버튼을 누르면 쿠팡이 열려요.' : '잠시 후 자동으로 쿠팡 앱이 열립니다.'}</p>
    <a class="btn" id="openBtn" href="${isFallback ? escHtml(AFFILIATE_URL) : appAttr}">🛒 쿠팡 앱 열기</a>
    <a class="weblink" id="webLink" href="${webAttr}">웹으로 열기</a>
    <footer>이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받을 수 있습니다.</footer>
  </main>
  <script>
  (function () {
    var APP = ${isFallback ? "''" : appJson};
    var btn = document.getElementById('openBtn');
    btn.addEventListener('click', function (e) {
      if (!APP) return;
      e.preventDefault();
      window.location.href = APP;
    });
    if (APP) {
      // 로드 즉시 쿠팡 앱으로 직행. 웹으로 넘기는 자동 타이머는 두지 않는다.
      window.location.href = APP;
    }
  })();
  </script>
</body>
</html>`;
}

async function handleOpen() {
  let appScheme = '';
  let webUrl = '';
  try {
    const r = await fetchCoupang();
    appScheme = r.appScheme;
    webUrl = r.webUrl || r.html.match(/https:\/\/www\.coupang\.com\/[^'"\s<]+/)?.[0] || '';
  } catch (e) {
    appScheme = '';
  }
  const html = renderPage(appScheme, webUrl);
  return new Response(html, {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store, no-cache, must-revalidate',
      'Pragma': 'no-cache',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'no-referrer',
    },
  });
}
