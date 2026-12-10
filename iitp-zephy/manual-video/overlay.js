// 화면 위 모션 효과 층: 커서, 클릭 파동, 강조 박스, 단계 배지, 자막
(() => {
  if (window.__ov) return;
  const css = `
  #ov-root{position:fixed;inset:0;pointer-events:none;z-index:2147483000;font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","WenQuanYi Zen Hei",sans-serif}
  #ov-spot{position:fixed;border:3px solid #ffb020;border-radius:12px;box-shadow:0 0 0 9999px rgba(8,18,40,.50),0 0 24px rgba(255,176,32,.55);opacity:0;transition:all .6s cubic-bezier(.4,0,.2,1)}
  #ov-cur{position:fixed;left:0;top:0;width:30px;height:30px;transform:translate(640px,800px);transition:transform .8s cubic-bezier(.45,.05,.25,1),opacity .3s;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}
  .ov-rip{position:fixed;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;border:3px solid #ffb020;animation:ovrip .65s ease-out forwards}
  @keyframes ovrip{from{transform:scale(.4);opacity:1}to{transform:scale(3.6);opacity:0}}
  #ov-step{position:fixed;left:28px;top:22px;display:flex;align-items:center;gap:12px;background:rgba(255,255,255,.96);color:#14306b;border-radius:999px;padding:8px 20px 8px 8px;box-shadow:0 6px 20px rgba(0,0,0,.22);transform:translateX(-130%);transition:transform .7s cubic-bezier(.2,.9,.3,1.1)}
  #ov-step b{display:inline-grid;place-items:center;width:38px;height:38px;border-radius:50%;background:#ffb020;color:#14306b;font-size:17px;font-weight:800}
  #ov-step span{font-size:19px;font-weight:800;letter-spacing:-.3px}
  #ov-cap{position:fixed;left:50%;bottom:30px;max-width:1080px;transform:translate(-50%,24px);opacity:0;background:rgba(12,28,64,.92);color:#fff;border-radius:14px;padding:14px 28px 15px;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.3);transition:opacity .45s,transform .45s}
  #ov-cap.on{opacity:1;transform:translate(-50%,0)}
  #ov-cap .m{font-size:23px;font-weight:700;line-height:1.45;letter-spacing:-.4px;word-break:keep-all}
  #ov-cap .s{font-size:16px;color:#ffd27a;margin-top:4px;font-weight:600;word-break:keep-all}
  `;
  const st = document.createElement('style'); st.textContent = css; document.documentElement.appendChild(st);
  const root = document.createElement('div'); root.id = 'ov-root';
  root.innerHTML = `<div id="ov-spot"></div><div id="ov-step"><b></b><span></span></div><div id="ov-cap"><div class="m"></div><div class="s"></div></div>
  <svg id="ov-cur" viewBox="0 0 24 24"><path d="M4 2l15 11.2-6.6.9 3.9 7.6-2.9 1.4-3.8-7.7L4 20z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>`;
  document.documentElement.appendChild(root);
  const $ = (id) => document.getElementById(id);
  let cx = 640, cy = 800;
  window.__ov = {
    caption(m, s) {
      const c = $('ov-cap');
      if (!m) { c.classList.remove('on'); return; }
      const show = () => { c.querySelector('.m').textContent = m; c.querySelector('.s').textContent = s || ''; c.querySelector('.s').style.display = s ? 'block' : 'none'; c.classList.add('on'); };
      if (c.classList.contains('on')) { c.classList.remove('on'); setTimeout(show, 380); } else show();
    },
    step(n, t) {
      const e = $('ov-step');
      if (!n) { e.style.transform = 'translateX(-130%)'; return; }
      e.style.transform = 'translateX(-130%)';
      setTimeout(() => { e.querySelector('b').textContent = n; e.querySelector('span').textContent = t; e.style.transform = 'translateX(0)'; }, 350);
    },
    move(x, y, ms) { const c = $('ov-cur'); c.style.transitionDuration = (ms || 800) + 'ms, .3s'; c.style.transform = `translate(${x}px,${y}px)`; cx = x; cy = y; },
    ripple() { const r = document.createElement('div'); r.className = 'ov-rip'; r.style.left = cx + 'px'; r.style.top = cy + 'px'; root.appendChild(r); setTimeout(() => r.remove(), 700); },
    cursor(on) { $('ov-cur').style.opacity = on ? 1 : 0; },
    spot(r, pad) {
      const s = $('ov-spot');
      if (!r) { s.style.opacity = 0; return; }
      pad = pad ?? 8;
      Object.assign(s.style, { left: (r.x - pad) + 'px', top: (r.y - pad) + 'px', width: (r.w + pad * 2) + 'px', height: (r.h + pad * 2) + 'px', opacity: 1 });
    },
  };
})();
