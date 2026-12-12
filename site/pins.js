// Station pins from the web walkthrough. Each pin shows a signed balance.
'use strict';
window.Pins = (function () {
  const P = {good: '#006334', caution: '#A84900', unknown: '#3A475A', rim: '#FFFFFF', outline: '#192330', rimW: 2, olW: 1};
  const NUM_FONT = '600 {s}px "Barlow Condensed", "Arial Narrow", sans-serif';
  const RATIO = Math.min(3, Math.max(2, Math.ceil(window.devicePixelRatio || 1)));

  function canvas(w, h) {
    const c = document.createElement('canvas');
    c.width = Math.ceil(w * RATIO); c.height = Math.ceil(h * RATIO);
    const ctx = c.getContext('2d');
    ctx.scale(RATIO, RATIO);
    return { c, ctx, w, h };
  }

  function done(k) {
    const data = k.ctx.getImageData(0, 0, k.c.width, k.c.height);
    return { image: { width: k.c.width, height: k.c.height, data: new Uint8Array(data.data.buffer) }, options: { pixelRatio: RATIO } };
  }

  function station(role, text, hollow) {
    const side = 25, rad = 6, rim = P.rimW, ol = P.olW, outer = side / 2 + rim + ol;
    const w = outer * 2 + 2, cx = w / 2, cy = outer + 1, stem = 7;
    const h = cy + outer + stem + 1;
    const k = canvas(w, h), ctx = k.ctx;
    function rr(half, rr_) {
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(cx - half, cy - half, half * 2, half * 2, rr_);
      else ctx.rect(cx - half, cy - half, half * 2, half * 2);
    }
    // stem
    ctx.beginPath(); ctx.moveTo(cx - 5, cy + outer - 2); ctx.lineTo(cx, cy + outer + stem); ctx.lineTo(cx + 5, cy + outer - 2); ctx.closePath();
    ctx.fillStyle = P.outline; ctx.fill();
    rr(outer, rad + rim + ol); ctx.fillStyle = P.outline; ctx.fill();
    rr(side / 2 + rim, rad + rim); ctx.fillStyle = P.rim; ctx.fill();
    let ink = '#FFFFFF';
    if (hollow === '1') {
      rr(side / 2 - 1.25, rad - 1); ctx.strokeStyle = P.unknown; ctx.lineWidth = 2.5; ctx.stroke(); ink = P.unknown;
    } else { rr(side / 2, rad); ctx.fillStyle = P[role] || P.unknown; ctx.fill(); }
    ctx.fillStyle = ink;
    ctx.font = NUM_FONT.replace('{s}', text.length > 2 ? 14 : 16);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(text, cx, cy + 1);
    return done(k);
  }

  function stationRole(s) {
    const b = s.current - s.target;
    if (b < 0) return { role: 'caution', text: '\u2212' + Math.abs(b), hollow: false, balance: b };
    if (b === 0) return { role: 'good', text: '0', hollow: false, balance: b };
    return { role: 'unknown', text: '+' + b, hollow: true, balance: b };
  }

  function make(id) {
    const [, kind, role, text, hollow] = id.split('|');
    return kind === 'st' ? station(role, text, hollow) : null;
  }
  return {make, stationRole};
})();
