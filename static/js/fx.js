/* Укратомприлад: motion layer from the prototype (v3). Content is fully visible without JS;
   prefers-reduced-motion turns everything off (the hero chamber draws one still frame). */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Wilson cloud chamber (hero canvas) ---------- */
  function chamber() {
    var cv = document.querySelector(".chamber");
    if (!cv || !cv.getContext) return;
    var ctx = cv.getContext("2d"), hero = cv.parentNode, W = 0, H = 0, tracks = [], raf = 0, vis = true,
        last = 0, nextSpawn = 0, lastPtr = 0, px = 0, py = 0;
    function narrow() { return window.innerWidth < 720; }
    function size() {
      var d = Math.min(window.devicePixelRatio || 1, 2), r = hero.getBoundingClientRect();
      W = r.width; H = r.height;
      cv.width = Math.round(W * d); cv.height = Math.round(H * d);
      ctx.setTransform(d, 0, 0, d, 0, 0);
    }
    function rnd(a, b) { return a + Math.random() * (b - a); }
    function spawn(x, y, ang) {
      var r = Math.random(), kind = r < .45 ? "alpha" : r < .85 ? "beta" : "gamma";
      if (x == null) {
        if (Math.random() < .55) { x = rnd(0, W); y = rnd(0, H); ang = rnd(0, 6.283); }
        else { x = Math.random() < .5 ? rnd(W * .55, W) : rnd(0, W * .15); y = rnd(0, H); ang = Math.atan2(H / 2 - y, W / 2 - x) + rnd(-.9, .9); }
      }
      tracks.push({
        k: kind, pts: [[x, y]], a: ang,
        step: kind === "alpha" ? 3.4 : kind === "beta" ? 3 : 4.6,
        max: kind === "alpha" ? rnd(18, 34) : kind === "beta" ? rnd(90, 170) : rnd(60, 110),
        curve: kind === "beta" ? rnd(.02, .055) * (Math.random() < .5 ? -1 : 1) : kind === "gamma" ? rnd(-.004, .004) : rnd(-.006, .006),
        w: kind === "alpha" ? 3.2 : kind === "beta" ? 1.7 : 1.1, al: kind === "alpha" ? .9 : kind === "beta" ? .62 : .35,
        fade: 0, done: false
      });
      if (tracks.length > (narrow() ? 8 : 20)) tracks.shift();
    }
    function grow(t, n) {
      for (var i = 0; i < n && !t.done; i++) {
        var p = t.pts[t.pts.length - 1];
        if (t.k === "beta") t.curve *= 1.012; /* the spiral tightens as the particle loses energy */
        if (t.k === "gamma" && Math.random() < .04) t.a += rnd(-.5, .5);
        t.a += t.curve;
        t.pts.push([p[0] + Math.cos(t.a) * t.step, p[1] + Math.sin(t.a) * t.step]);
        if (t.pts.length >= t.max) t.done = true;
      }
    }
    function draw() {
      ctx.clearRect(0, 0, W, H); ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (var i = 0; i < tracks.length; i++) {
        var t = tracks[i], n = t.pts.length, a = t.al * Math.max(0, 1 - t.fade);
        if (a <= .01 || n < 2) continue;
        ctx.lineWidth = t.w;
        for (var j = 1; j < n; j++) {
          var f = j / n;
          ctx.strokeStyle = "rgba(127,214,165," + (a * (t.done ? 1 : .35 + .65 * f) * (t.k === "alpha" ? 1 : .25 + .75 * f)).toFixed(3) + ")";
          ctx.beginPath(); ctx.moveTo(t.pts[j - 1][0], t.pts[j - 1][1]); ctx.lineTo(t.pts[j][0], t.pts[j][1]); ctx.stroke();
        }
        if (!t.done) {
          ctx.fillStyle = "rgba(200,255,225," + (a * .9).toFixed(3) + ")";
          ctx.beginPath(); ctx.arc(t.pts[n - 1][0], t.pts[n - 1][1], t.w * 1.1, 0, 6.283); ctx.fill();
        }
      }
    }
    function frame(ts) {
      raf = 0;
      if (!vis || document.hidden) return;
      var dt = Math.min(ts - last, 50) || 16; last = ts;
      if (ts > nextSpawn) { spawn(); nextSpawn = ts + rnd(220, 700); }
      for (var i = tracks.length - 1; i >= 0; i--) {
        var t = tracks[i];
        if (!t.done) grow(t, Math.max(1, Math.round(dt / 16 * (t.k === "alpha" ? 1.5 : 2.5))));
        else { t.fade += dt / (t.k === "alpha" ? 900 : 1700); if (t.fade >= 1) tracks.splice(i, 1); }
      }
      draw(); raf = requestAnimationFrame(frame);
    }
    function start() { if (!raf && vis && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); } }
    size();
    if (reduce) { /* one still frame */
      for (var i = 0; i < 9; i++) { spawn(); var t = tracks[tracks.length - 1]; grow(t, 999); t.fade = .35; }
      draw();
      window.addEventListener("resize", function () { size(); draw(); });
      return;
    }
    start();
    window.addEventListener("resize", size);
    document.addEventListener("visibilitychange", start);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (e) { vis = e[0].isIntersecting; if (vis) start(); }).observe(hero);
    }
    hero.addEventListener("pointermove", function (e) {
      var now = performance.now();
      if (now - lastPtr < 260) return;
      var r = hero.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, dx = x - px, dy = y - py;
      px = x; py = y; lastPtr = now;
      if (Math.abs(dx) + Math.abs(dy) > 4) spawn(x, y, Math.atan2(dy, dx) + rnd(-.35, .35));
    });
  }

  /* ---------- GSAP layer ---------- */
  function motion() {
    var gsap = window.gsap, ST = window.ScrollTrigger;
    if (reduce || !gsap || !ST) return;
    gsap.registerPlugin(ST);
    document.documentElement.classList.add("fx");

    /* smooth scrolling (wheel only; touch and keyboard stay native) */
    var lenis = null;
    if (window.Lenis) {
      lenis = new window.Lenis({ lerp: .12, wheelMultiplier: 1, smoothWheel: true });
      lenis.on("scroll", ST.update);
      gsap.ticker.add(function (t) { lenis.raf(t * 1000); });
      gsap.ticker.lagSmoothing(0);
    }

    /* hero H1: words slide up from under a mask; screen readers get the plain sentence */
    var h1 = document.querySelector(".hero h1");
    if (h1) {
      var text = h1.textContent.trim(), sr = document.createElement("span");
      sr.className = "sr"; sr.textContent = text;
      var vis = document.createElement("span");
      vis.setAttribute("aria-hidden", "true");
      text.split(/\s+/).forEach(function (w, i) {
        if (i) vis.appendChild(document.createTextNode(" "));
        var outer = document.createElement("span"), inner = document.createElement("span");
        outer.className = "w"; inner.textContent = w; outer.appendChild(inner); vis.appendChild(outer);
      });
      h1.textContent = ""; h1.appendChild(sr); h1.appendChild(vis);
      gsap.from(".hero h1 .w>span", { yPercent: 110, duration: .9, ease: "power4.out", stagger: .045, delay: .1 });
      gsap.from(".hero-copy>:not(h1)", { opacity: 0, y: 16, duration: .7, ease: "power3.out", stagger: .1, delay: .55, clearProps: "all" });
    }

    /* fact counters; screen readers get the final value at once */
    gsap.utils.toArray(".fact b").forEach(function (b) {
      var final = b.textContent.trim(), m = final.match(/^(\d+)(.*)$/);
      if (!m) return;
      var end = +m[1], suf = m[2], o = { v: end > 1900 ? 1950 : 0 }, sr = document.createElement("span");
      sr.className = "sr"; sr.textContent = final;
      b.parentNode.insertBefore(sr, b); b.setAttribute("aria-hidden", "true");
      ST.create({ trigger: b, start: "top 92%", once: true, onEnter: function () {
        gsap.to(o, { v: end, duration: 1.4, ease: "power2.out",
          onUpdate: function () { b.textContent = Math.round(o.v) + suf; },
          onComplete: function () { b.textContent = final; } });
      } });
    });
    gsap.from(".facts", { y: 40, opacity: 0, duration: .8, ease: "power3.out", delay: .7, clearProps: "all" });

    /* blocks appear on scroll */
    var sel = "section:not(.hero):not(.pagehead) .wrap>.eyebrow,section:not(.hero):not(.pagehead) .wrap>h2," +
              "section:not(.hero):not(.pagehead) .wrap>.lead,.dirs>*,.projs>*,.logos>*,.chips,.certs>*,.cols>*,.adv>*,.team>*,.contact form";
    var els = gsap.utils.toArray(sel);
    function reveal(batch) { gsap.to(batch, { opacity: 1, y: 0, duration: .75, ease: "power3.out", stagger: .08, overwrite: true, clearProps: "opacity,transform" }); }
    gsap.set(els, { opacity: 0, y: 28 });
    ST.batch(els, { start: "top 90%", end: "bottom top", onEnter: reveal, onLeave: reveal, once: true });

    /* marquee: speed follows scroll velocity */
    var tr = document.querySelector(".band-track");
    if (tr) {
      var x = 0, third = 0, base = .55, vel = 0, orig = tr.innerHTML;
      var measure = function () { tr.innerHTML = orig + orig + orig; third = tr.scrollWidth / 3; };
      measure();
      window.addEventListener("resize", measure);
      gsap.ticker.add(function () {
        var v = lenis ? lenis.velocity : 0;
        vel += ((Math.abs(v) || 0) - vel) * .08;
        x -= base + vel * .35;
        if (-x >= third) x += third;
        tr.style.transform = "translate3d(" + x + "px,0,0)";
      });
    }
    window.addEventListener("load", function () { ST.refresh(); });
  }

  /* ---------- cursor spotlight on cards ---------- */
  function spot() {
    [].forEach.call(document.querySelectorAll(".proj,.fact,.dir"), function (c) {
      c.classList.add("spot");
      c.addEventListener("pointermove", function (e) {
        var r = c.getBoundingClientRect();
        c.style.setProperty("--mx", (e.clientX - r.left) + "px");
        c.style.setProperty("--my", (e.clientY - r.top) + "px");
      });
    });
  }

  function init() { chamber(); spot(); motion(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
