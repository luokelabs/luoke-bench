// Dark mode for a page that was made light: run at the end of <body> (screen/variants/gen.py puts it there), before the
// screenshot. Like a browser's or an app's own dark theme, not a negative: every element's computed colours are mapped
// one by one: light backgrounds go dark grey, dark text goes light, coloured things (buttons, badges, prices, avatars)
// keep their hue and get a little darker (backgrounds) or lighter (text) so they still read. Emoji are glyphs and are
// left alone; there are no photos on our pages (pictures are CSS colour blocks, mapped as backgrounds).
(function () {
  function parse(c) {
    var m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/.exec(c);
    return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
  }
  function hsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    var mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, h = 0, s = 0, d = mx - mn;
    if (d) {
      s = l > .5 ? d / (2 - mx - mn) : d / (mx + mn);
      h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
      h *= 60;
    }
    return [h, s, l];
  }
  function out(h, s, l, a) {
    var c = 'hsl(' + h.toFixed(1) + ',' + (s * 100).toFixed(1) + '%,' + (l * 100).toFixed(1) + '%)';
    return a < 1 ? c.replace('hsl(', 'hsla(').replace(')', ',' + a + ')') : c;
  }
  function bg(c) {
    var p = parse(c); if (!p || p[3] === 0) return null;
    var x = hsl(p[0], p[1], p[2]), h = x[0], s = x[1], l = x[2];
    if (p[3] < 1 && p[0] + p[1] + p[2] < 60) return null;            // black veils (rgba(0,0,0,.5)) stay
    if (s < .22 || l > .9) {                                          // white and greys: dark greys
      l = l >= .5 ? .09 + (1 - l) * .42 : Math.min(l, .22) * .9 + .04;
      s = Math.min(s, .12);
    } else if (l > .72) {                                             // pale tints: a dark tint of the same hue
      l = .13 + (1 - l) * .35; s = s * .55;
    } else {                                                          // real colour: a bit darker, same hue
      l = Math.min(l, .5) * .85; s = s * .9;
    }
    return out(h, s, l, p[3]);
  }
  function fg(c) {
    var p = parse(c); if (!p || p[3] === 0) return null;
    var x = hsl(p[0], p[1], p[2]), h = x[0], s = x[1], l = x[2];
    if (s < .22) { if (l <= .55) l = .93 - l * .62; }                 // black and grey text: light; white text stays
    else if (l < .66) { l = Math.max(.66, l + .12); s = Math.min(s, .85); }   // coloured text: lighter
    return out(h, s, l, p[3]);
  }
  function border(c) {
    var p = parse(c); if (!p || p[3] === 0) return null;
    var x = hsl(p[0], p[1], p[2]), h = x[0], s = x[1], l = x[2];
    if (s < .22 || l > .88) { l = l >= .5 ? .18 + (1 - l) * .4 : .3 + l * .3; s = Math.min(s, .1); }
    else if (l > .72) { l = .25 + (1 - l) * .3; s *= .6; }
    else { l = Math.min(Math.max(l, .45), .6); }
    return out(h, s, l, p[3]);
  }
  var all = Array.prototype.slice.call(document.querySelectorAll('*'));
  var todo = [];
  all.forEach(function (el) {
    var cs = getComputedStyle(el), st = {};
    var b = bg(cs.backgroundColor), r = el.getBoundingClientRect(), pb = parse(cs.backgroundColor);
    // small dark marks drawn as boxes (signal bars, battery fill, dots, thin rules) are ink, not surfaces
    if (pb && pb[3] > 0 && r.width * r.height < 900 && r.width * r.height > 0 && hsl(pb[0], pb[1], pb[2])[1] < .22 && hsl(pb[0], pb[1], pb[2])[2] < .5) b = fg(cs.backgroundColor);
    // switches: an off track (pale grey pill) goes mid grey, a knob (small white circle) stays white, as in iOS dark
    if (pb && pb[3] > 0 && hsl(pb[0], pb[1], pb[2])[1] < .22 && hsl(pb[0], pb[1], pb[2])[2] > .75) {
      var rad = parseFloat(cs.borderTopLeftRadius) || 0;
      if (r.width >= 30 && r.width <= 70 && r.height >= 14 && r.height <= 40 && rad >= r.height / 2 - 1 && r.width > r.height * 1.3) b = 'hsl(240,3%,26%)';
      else if (r.width <= 34 && Math.abs(r.width - r.height) < 2 && rad >= r.width / 2 - 1 && r.width >= 10) b = 'hsl(0,0%,96%)';
    }
    if (b) st.backgroundColor = b;
    if (cs.backgroundImage && cs.backgroundImage.indexOf('gradient') >= 0)
      st.backgroundImage = cs.backgroundImage.replace(/rgba?\([^)]*\)/g, function (m) { return bg(m) || m; });
    var f = fg(cs.color); if (f) st.color = f;
    ['Top', 'Right', 'Bottom', 'Left'].forEach(function (k) {
      if (parseFloat(cs['border' + k + 'Width']) > 0) { var d = border(cs['border' + k + 'Color']); if (d) st['border' + k + 'Color'] = d; }
    });
    if (cs.outlineStyle !== 'none') { var o = border(cs.outlineColor); if (o) st.outlineColor = o; }
    if (cs.boxShadow && cs.boxShadow !== 'none') st.boxShadow = cs.boxShadow.replace(/rgba?\([^)]*\)/g, 'rgba(0,0,0,.45)');
    if (el instanceof SVGElement) {
      if (cs.fill && cs.fill.indexOf('rgb') === 0) { var fl = parse(cs.fill), xh = hsl(fl[0], fl[1], fl[2]);
        st.fill = (xh[2] > .85 && xh[1] < .3) ? bg(cs.fill) : fg(cs.fill); }
      if (cs.stroke && cs.stroke.indexOf('rgb') === 0) st.stroke = fg(cs.stroke);
    }
    ['::before', '::after'].forEach(function (ps) {
      var pc = getComputedStyle(el, ps);
      if (!pc.content || pc.content === 'none' || pc.content === 'normal') return;
      // pseudo-elements are marks (battery fill, dots, ticks): a dark grey fill goes light like text
      var pp = parse(pc.backgroundColor), pb2 = bg(pc.backgroundColor);
      if (pp && pp[3] > 0) { var ph = hsl(pp[0], pp[1], pp[2]); if (ph[1] < .22 && ph[2] < .5) pb2 = fg(pc.backgroundColor); }
      todo.push([el, ps, pb2, fg(pc.color), parseFloat(pc.borderTopWidth) > 0 ? border(pc.borderTopColor) : null]);
    });
    el.__dk = st;
  });
  // set with !important: some pages force a colour with !important in their own CSS
  all.forEach(function (el) {
    for (var k in el.__dk) el.style.setProperty(k.replace(/[A-Z]/g, function (c) { return '-' + c.toLowerCase(); }), el.__dk[k], 'important');
  });
  var css = '', n = 0;
  todo.forEach(function (t) {
    var cls = 'dk' + (n++); t[0].classList.add(cls);
    var r = [];
    if (t[2]) r.push('background-color:' + t[2] + ' !important');
    if (t[3]) r.push('color:' + t[3] + ' !important');
    if (t[4]) r.push('border-color:' + t[4] + ' !important');
    if (r.length) css += '.' + cls + t[1] + '{' + r.join(';') + '}';
  });
  var root = document.documentElement, body = document.body;
  if (!parse(getComputedStyle(body).backgroundColor) || parse(getComputedStyle(body).backgroundColor)[3] === 0) body.style.backgroundColor = '#17181a';
  root.style.backgroundColor = getComputedStyle(body).backgroundColor;
  root.style.colorScheme = 'dark';
  var s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
})();
