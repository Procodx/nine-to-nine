import Lenis from 'lenis';
import { SHOP } from './shop.js';
import SPOTW from './spots.json';
import SPOTT from './spots-tall.json';
const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const { min, max, floor, round, exp, PI, random } = Math, clamp = (x, a = 0, b = 1) => min(b, max(a, x)), lerp = (a, b, t) => a + (b - a) * t, inv = (a, b, x) => clamp((x - a) / (b - a));
const ease = (t) => t*t*t*(t*(6*t-15)+10), track = (K, f, e = (t) => t) => { let i = 0; while (i < K.length - 2 && f > K[i+1][0]) i++; return lerp(K[i][1], K[i+1][1], e(inv(K[i][0], K[i+1][0], f))); };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, test = location.hash === '#still';
const N = 134;

/* ---------- pictures, in packs: w = wide film, t = the tall one for phones ---------- */
const COUNT = 97531 /* filled in by build.mjs */, im = {}, asked = {}; let dirty = true, tall = false;
window.__pack = (o) => { for (const n in o) { const b = atob(o[n]), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); const m = new Image(); m.onload = () => { im[n] = m; dirty = true; }; m.src = URL.createObjectURL(new Blob([u], { type: 'image/webp' })); } };
async function fetchFilm(k) { if (asked[k]) return; asked[k] = 1; for (let i = 0; i < COUNT[k]; i++) await new Promise(r => { const s = document.createElement('script'); s.src = `frames/${k}${String(i).padStart(2, '0')}.js`; s.onload = s.onerror = () => { s.remove(); r(); }; document.head.append(s); }); setTimeout(() => document.documentElement.dataset.ready = k, 400); }
const id = (n) => String(n).padStart(3, '0'); let snug = false; // snug: too narrow for the wall lettering, so use the bottle with the full logo
const pic = (n) => tall ? im['t' + id(n)] : (snug && im['p' + id(n)]) || im['f' + id(n)];
const near = (n, d) => { for (let i = n; i >= 0 && i < N; i += d) if (pic(i)) return i; return -1; };

/* ---------- the film ---------- */
const cv = $('#film'), cx = cv.getContext('2d'); let vh = 1, top = 0, len = 1, last = -1, view = null;
const MAP = [[0,0],[.03,4],[.095,20],[.155,33],[.19,40],[.235,50],[.27,53],[.335,57],[.405,64],[.45,71],[.48,73],[.545,76.5],[.62,84],[.665,91],[.695,92.8],[.755,95.5],[.815,99.5],[.88,104.5],[.965,131],[1,133]];
const OFF = [[42,0],[52,1.7],[104,1.7],[116,0]], DIST = [[42,40],[52,22],[64,20],[71,22],[84,20],[91,22],[104,20],[116,38]];
const HOURS = [[0,9],[49,9],[54,9.08],[65,9.75],[73,10.5],[85,15],[93,17],[105,20],[131,21]];
function draw(f) {
  let a = near(floor(f), -1), b = near(floor(f) + 1, 1); if (a < 0) a = b; if (a < 0) return; if (b < 0) b = a;
  const t = b > a ? inv(.3, .7, inv(a, b, f)) : 0, W = cv.width, H = cv.height, iw = tall ? 600 : 1440, ih = tall ? 1200 : 810, s = max(W/iw, H/ih), w = W/s, h = H/s, off = track(OFF, f, ease), subj = tall ? .5 : .5 + off / (track(DIST, f, ease) * .6), aim = tall ? .5 : lerp(.5, lerp(.70, .635, inv(1, 1.6, W/H)), off/1.7), x = clamp(subj*iw - aim*w, 0, iw - w), y = (ih - h) * (tall ? .42 : .5);
  view = { x: x/iw, y: y/ih, w: w/iw, h: h/ih };
  const put = (n, al) => { const m = pic(n), k = m.naturalWidth/iw; cx.globalAlpha = al; cx.drawImage(m, x*k, y*k, w*k, h*k, 0, 0, W, H); };
  cx.imageSmoothingQuality = 'high'; put(a, 1); if (t > .01) put(b, t); cx.globalAlpha = 1; for (const d of [2,3,-1]) pic(floor(f)+d)?.decode?.().catch(() => {});
}
/* the thin line from a word to the thing itself */
const lead = $('#lead'), lp = lead.children[0], lc = lead.children[1];
function point(c, f, k) { if (!c || k < .02 || !view) { lead.style.opacity = 0; return; }
  const K = (tall ? SPOTT : SPOTW)[c.spot], i = floor(f), g = f - i, A = K[i], B = K[min(N-1, i+1)], sx = (lerp(A[0], B[0], g) - view.x)/view.w*cv.offsetWidth, sy = (lerp(A[1], B[1], g) - view.y)/view.h*cv.offsetHeight, r = c.name.getBoundingClientRect(), o = cv.getBoundingClientRect(), x0 = r.right - o.left + 12, y0 = r.top - o.top + r.height*.56, d = Math.hypot(sx-x0, sy-y0), R = 13, e = inv(.1, .9, k), ex = lerp(x0, sx - (sx-x0)/d*R, e), ey = lerp(y0, sy - (sy-y0)/d*R, e);
  lead.style.opacity = k; lp.setAttribute('d', d > R + 14 ? `M${x0.toFixed(1)} ${y0.toFixed(1)}L${ex.toFixed(1)} ${ey.toFixed(1)}` : ''); lc.setAttribute('cx', sx); lc.setAttribute('cy', sy); lc.style.opacity = inv(.7, 1, k); }

/* ---------- spray: mist that writes, then evaporates ---------- */
const mc = $('#mist'), mx = mc.getContext('2d'), mask = document.createElement('canvas'), kx = mask.getContext('2d'), tmp = document.createElement('canvas'), tx = tmp.getContext('2d'), spr = $('#spray'), puff = $('#puff'); let MW = 1, MH = 1, md = 1, bits = [], hold = null, sprayY = 0, lit = 0;
function sizeMist() { md = min(devicePixelRatio || 1, 1.5); MW = spr.clientWidth; MH = spr.clientHeight; for (const c of [mc, tmp]) { c.width = MW*md; c.height = MH*md; } mask.width = MW/4|0; mask.height = MH/4|0; sprayY = spr.offsetTop; }
const spot = document.createElement('canvas'); spot.width = spot.height = 64; { const s = spot.getContext('2d'), g = s.createRadialGradient(32,32,0,32,32,32); g.addColorStop(0,'rgba(143,17,21,.5)'); g.addColorStop(.5,'rgba(143,17,21,.16)'); g.addColorStop(1,'rgba(143,17,21,0)'); s.fillStyle = g; s.fillRect(0,0,64,64); }
function mist(dt) {
  if (hold) { lit = 1; if (hold.auto) { hold.t += dt; hold.x = MW*(.5 + .42*Math.sin(hold.t*1.7 - 1.4)); hold.y = MH*(.36 + .07*Math.sin(hold.t*4.1)); }
    for (let i = 0; i < 16; i++) { const a = random()*2*PI, r = random()**.7*min(MW,900)*.17; bits.push({ x: hold.x + Math.cos(a)*r*.25, y: hold.y + Math.sin(a)*r*.25, vx: Math.cos(a)*r*2.6, vy: Math.sin(a)*r*2.6, l: 1, s: .6 + random()*1.5 }); } const R = min(MW,900)*.22/4; kx.globalAlpha = .34; kx.drawImage(spot, hold.x/4 - R + (random()-.5)*R*.5, hold.y/4 - R + (random()-.5)*R*.5, R*2, R*2); kx.globalAlpha = 1; }
  if (!hold) lit -= dt/9;
  kx.globalCompositeOperation = 'destination-out'; kx.fillStyle = `rgba(0,0,0,${hold ? .004 : .009})`; kx.fillRect(0, 0, mask.width, mask.height); kx.globalCompositeOperation = 'source-over'; if (lit <= 0) lit = 0, kx.clearRect(0, 0, mask.width, mask.height);
  tx.setTransform(1,0,0,1,0,0); tx.globalCompositeOperation = 'source-over'; tx.clearRect(0,0,tmp.width,tmp.height); tx.scale(md, md); tx.fillStyle = '#8f1115'; tx.textAlign = 'center'; tx.textBaseline = 'middle'; const two = MW < 700, fs = two ? MW*.27 : min(MW*.172, MH*.42); tx.font = `300 ${fs}px "Kalnia Variable", serif`; if (two) { tx.fillText('still', MW/2, MH*.27); tx.fillText('here', MW/2, MH*.27 + fs); } else tx.fillText('still here', MW/2, MH*.38); mx.setTransform(1,0,0,1,0,0); mx.clearRect(0,0,mc.width,mc.height); mx.globalAlpha = .045; mx.drawImage(tmp, 0, 0); mx.globalAlpha = 1; /* a trace of the words, so there is something to look for */ tx.globalCompositeOperation = 'destination-in'; tx.imageSmoothingQuality = 'high'; tx.drawImage(mask, 0, 0, MW, MH);
  mx.globalAlpha = .13; mx.drawImage(mask, 0, 0, mc.width, mc.height); mx.globalAlpha = 1; mx.drawImage(tmp, 0, 0); mx.scale(md, md); mx.fillStyle = '#8f1115';
  bits = bits.filter(p => (p.l -= dt*1.5) > 0); for (const p of bits) { p.x += p.vx*dt; p.y += p.vy*dt; p.vx *= .95; p.vy = p.vy*.95 + 14*dt; mx.globalAlpha = p.l*.42; mx.beginPath(); mx.arc(p.x, p.y, p.s, 0, 7); mx.fill(); } mx.globalAlpha = 1;
}
let ac, hiss; function sound(on) { try { ac ||= new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); if (on && !hiss) { const b = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = random()*2-1; const s = ac.createBufferSource(); s.buffer = b; s.loop = true; const q = ac.createBiquadFilter(); q.type = 'highpass'; q.frequency.value = 5200; const g = ac.createGain(); g.gain.setValueAtTime(0, ac.currentTime); g.gain.linearRampToValueAtTime(.10, ac.currentTime + .03); s.connect(q).connect(g).connect(ac.destination); s.start(); hiss = { s, g }; } else if (!on && hiss) { hiss.g.gain.linearRampToValueAtTime(0, ac.currentTime + .09); hiss.s.stop(ac.currentTime + .12); hiss = null; } } catch {} }
const tag = $('#tag'), tt = tag.children[1], tp = { x: 0, y: 0, tx: 0, ty: 0, live: false };
const stop = () => { if (hold) { hold = null; sound(false); puff.textContent = 'Hold to spray'; tag.classList.remove('on'); tt.textContent = 'Hold again'; } };
const start = () => { sound(true); tag.classList.add('on', 'used'); tt.textContent = 'Keep holding'; };
spr.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' || hold) { Object.assign(tp, { tx: at(e).x, ty: at(e).y, live: true }); } tag.style.visibility = e.target.closest('button') ? 'hidden' : 'visible'; }); spr.addEventListener('pointerleave', () => { tp.live = false; tag.style.visibility = 'visible'; }); spr.addEventListener('contextmenu', (e) => e.preventDefault());
function moveTag(now) { if (hold?.auto) { tp.tx = hold.x; tp.ty = hold.y; } else if (!tp.live) { tp.tx = MW/2 - (MW < 700 ? 0 : 110); tp.ty = MH*(MW < 700 ? .60 : .62) + (calm ? 0 : Math.sin(now/600)*5); } tp.x += (tp.tx - tp.x)*(tp.live ? .5 : .14); tp.y += (tp.ty - tp.y)*(tp.live ? .5 : .14); const flip = tp.x > MW - 250; tag.style.transform = `translate3d(${tp.x.toFixed(1)}px,${tp.y.toFixed(1)}px,0)`; if (MW < 700) { const w = tt.offsetWidth, l = clamp(tp.x - w/2, 12, MW - w - 12); tt.style.transform = `translate(${(l - tp.x - 43).toFixed(1)}px,-60px)`; } else tt.style.transform = flip ? 'translateX(calc(-100% - 86px))' : ''; }
const at = (e) => { const r = spr.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
spr.addEventListener('pointerdown', (e) => { if (e.target.closest('button')) return; hold = at(e); Object.assign(tp, { tx: hold.x, ty: hold.y, live: true }); start(); }); addEventListener('pointermove', (e) => { if (hold && !hold.auto) Object.assign(hold, at(e)); }); for (const n of ['pointerup','pointercancel','blur']) addEventListener(n, stop);
const auto = () => { hold = { auto: 1, t: 0, x: MW*.1, y: MH*.36 }; tag.style.visibility = 'visible'; start(); puff.textContent = 'Spraying'; }; puff.addEventListener('pointerdown', auto); puff.addEventListener('contextmenu', (e) => e.preventDefault()); puff.addEventListener('keydown', (e) => { if ((e.key === ' ' || e.key === 'Enter') && !hold) { e.preventDefault(); auto(); } }); puff.addEventListener('keyup', stop);

/* ---------- wear time ---------- */
const curve = [(h) => exp(-h/.55), (h) => (1 - exp(-(h + .12)/.5)) * exp(-((max(0, h - 2)/5.2) ** 2)), (h) => (1 - exp(-(h + .1)/4.4)) * exp(-((h/17) ** 3))], names = ['bergamot','rose','oud'], hrs = $('#hrs');
const clock = (h) => { const m = round((h % 24) * 60), H = floor(m/60) % 24, M = m % 60; return `${H % 12 || 12}:${String(M).padStart(2,'0')} ${H < 12 ? 'am' : 'pm'}`; };
function wear() { const h = +hrs.value, v = curve.map(c => clamp(c(h))); v.forEach((x, i) => { const s = $('#n' + i).style; s.setProperty('--w', round(100 + 600*x)); s.setProperty('--o', (.10 + .90*x).toFixed(3)); }); const on = names.map((n, i) => [n, v[i]]).sort((a, b) => b[1] - a[1]).filter(x => x[1] > .22).map(x => x[0]); hrs.setAttribute('aria-valuetext', clock(9 + h));
  $('#smell').textContent = h >= 11.5 ? `At ${clock(9 + h)} it is quiet, and it is oud. Somebody will still ask.` : `At ${clock(9 + h)} you smell mostly of ${on[0]}${on[1] ? `, with ${on[1]} behind it` : ''}.`; }
hrs.oninput = wear; wear();

/* ---------- the seven, hour by hour ---------- */
const ROWS = [['Bergamot','#8f9c1c',0,1.1,'peel, bright and bitter'],['Pink pepper','#d8695f',0,1.8,'fizz'],['Rose','#bd1739',.4,7.4,'soft, a little sharp'],['Clove','#7a3b1a',1.4,8.6,'warm, dry'],['Oud','#2a1210',2.8,12,'dark wood, smoke'],['Amber','#c96f16',2.2,12,'sticky, sweet'],['Vanilla','#4d2b1b',4.6,12,'round, calm']];
$('#rows').innerHTML = ROWS.map(([n, c, a, b, t]) => { const wide = b - a > 4; return `<div class="row"><h3>${n}</h3><div class="bar"><i style="left:${a/12*100}%;width:${(b-a)/12*100}%;background:${c}"></i><span style="left:calc(${(wide ? a : b)/12*100}% + ${wide ? 20 : 12}px);${wide ? 'color:#fff1ea' : ''}">${t}</span></div></div>`; }).join('');

/* ---------- order ---------- */
const money = (p) => SHOP.currency + p.toLocaleString('en-NG'), buy = $('#buy');
$('#sizes').insertAdjacentHTML('beforeend', SHOP.sizes.map((s, i) => `<label class="size"><input type="radio" name="size" value="${i}" ${i === 1 ? 'checked' : ''}><b>${s.ml} ml</b><span>${s.note}</span><strong>${money(s.price)}</strong></label>`).join(''));
const link = () => { const s = SHOP.sizes[+$('input[name=size]:checked').value]; buy.href = `https://wa.me/${SHOP.whatsapp}?text=${encodeURIComponent(SHOP.message(s.ml, money(s.price)))}`; }; $('#sizes').onchange = link; link();

/* ---------- loop ---------- */
const lenis = calm || test ? null : new Lenis({ lerp: .08, wheelMultiplier: .9 }), caps = $$('.cap').map(el => { const [a, b] = el.dataset.f.split(',').map(Number); return { el, a, b, spot: el.dataset.spot, name: el.querySelector('h2 span') }; }), ck = $('#clock'), nav = $('nav').style, root = document.documentElement.style; let ends = {}, prev = 0, shown = 0, was = 0;
function layout() { vh = innerHeight; tall = innerWidth/vh < .8; snug = innerWidth/vh < 1.62; fetchFilm(tall ? 't' : 'w'); const n = $('#night'); top = n.offsetTop; len = max(1, n.offsetHeight - vh); const d = min(devicePixelRatio || 1, 2); cv.width = min(1920, cv.offsetWidth*d); cv.height = cv.width * cv.offsetHeight / cv.offsetWidth; ends = { spray: $('#spray').offsetTop, last: $('#last').offsetTop, shop: $('#shop').offsetTop }; sizeMist(); dirty = true; }
function frame(now) {
  const dt = min(.05, (now - prev)/1000 || .016); prev = now; const y = lenis ? lenis.scroll : scrollY, p = clamp((y - top)/len), want = track(MAP, p), idle = Math.abs(want - was) < .012; was = want; // at rest, settle on a real frame so nothing looks doubled
  shown += ((idle ? round(want) : want) - shown) * (test || !lenis ? 1 : idle ? min(1, dt*9) : min(1, dt*22)); if (Math.abs(shown - round(shown)) < .004) shown = round(shown); const f = shown;
  if (y < ends.spray && (dirty || f !== last)) { dirty = false; last = f; draw(f); root.setProperty('--ink', f > 87.5 ? '#fff1ea' : '#2a0407'); let best = null, bk = 0; for (const c of caps) { const e = min(1.2, (c.b - c.a)*.2), k = inv(c.a, c.a + e, f) * (1 - inv(c.b - e, c.b, f)); c.el.style.opacity = k.toFixed(3); c.el.style.visibility = k > .01 ? 'visible' : 'hidden'; if (c.spot && k > .01 && view) { const P = (tall ? SPOTT : SPOTW)[c.spot][round((c.a + c.b)/2)]; c.el.style.top = `${((P[1] - view.y)/view.h*cv.offsetHeight - c.name.offsetHeight*.56).toFixed(1)}px`; } if (c.spot && k > bk) { best = c; bk = k; } } point(best, f, bk); }
  ck.textContent = y < ends.spray - 40 ? clock(track(HOURS, f)) : '9:00 pm'; const Y = y + 40; nav.opacity = y > ends.spray + vh*.3 ? 0 : 1; nav.setProperty('--navc', Y >= ends.spray || f <= 87.5 ? '#2a0407' : '#fff1ea');
  if (y + vh > sprayY && y < sprayY + MH) { mist(dt); moveTag(now); } else stop();
}
layout(); addEventListener('resize', () => { if (innerWidth < 800 && Math.abs(innerHeight - vh) < 130) return; layout(); }); document.fonts.load('300 40px "Kalnia Variable"').then(layout);
if (test) window.__t = { go(p) { scrollTo(0, top + p*len); dirty = true; frame(1000); frame(1016); } };
const loop = (n) => { lenis?.raf(n); frame(n); requestAnimationFrame(loop); }; requestAnimationFrame(loop);
