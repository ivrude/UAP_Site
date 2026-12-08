/* Укратомприлад: menu, «Company» dropdown, project photo carousel. Pages work without JS. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Burger menu (≤1129px) */
  var nav = document.getElementById("nav"), menuBtn = document.getElementById("menuBtn");
  function closeMenu(focusBtn) {
    if (!nav.classList.contains("open")) return;
    nav.classList.remove("open");
    menuBtn.setAttribute("aria-expanded", "false");
    if (focusBtn) menuBtn.focus();
  }
  if (nav && menuBtn) {
    menuBtn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
    nav.addEventListener("click", function (e) { if (e.target.closest("a")) closeMenu(false); });
  }

  /* «Company» dropdown: aria-expanded, Esc / outside click close, focus returns to the button */
  var dd = document.querySelector(".dd");
  if (dd) {
    var ddBtn = dd.querySelector(".dd-btn"), ddMenu = dd.querySelector(".dd-menu");
    var closeDd = function (focusBtn) {
      if (ddMenu.hidden) return;
      ddMenu.hidden = true;
      ddBtn.setAttribute("aria-expanded", "false");
      if (focusBtn) ddBtn.focus();
    };
    ddBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = ddMenu.hidden;
      ddMenu.hidden = !open;
      ddBtn.setAttribute("aria-expanded", String(open));
    });
    ddMenu.addEventListener("click", function (e) { if (e.target.closest("a")) closeDd(false); });
    document.addEventListener("click", function (e) { if (!dd.contains(e.target)) closeDd(false); });
    dd.addEventListener("focusout", function (e) {
      if (e.relatedTarget && !dd.contains(e.relatedTarget)) closeDd(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      if (!ddMenu.hidden) closeDd(dd.contains(document.activeElement));
      else if (nav && nav.classList.contains("open")) closeMenu(true);
    });
  }

  /* Carousel: buttons, arrow keys on the track, «1 / N» counter (aria-live) */
  [].forEach.call(document.querySelectorAll(".carousel"), function (c) {
    var track = c.querySelector(".car-track"), n = track.children.length,
        count = c.querySelector(".car-count"), prev = c.querySelector(".prev"), next = c.querySelector(".next");
    if (!prev || !next) return;
    function step(d) { track.scrollBy({ left: d * track.clientWidth, behavior: reduce ? "auto" : "smooth" }); }
    function update() {
      if (!track.clientWidth) return;
      var i = Math.round(track.scrollLeft / track.clientWidth);
      if (count) count.textContent = (i + 1) + " / " + n;
      prev.disabled = i === 0;
      next.disabled = i === n - 1;
    }
    prev.addEventListener("click", function () { step(-1); });
    next.addEventListener("click", function () { step(1); });
    var ticking = false;
    track.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(function () { ticking = false; update(); });
    });
    track.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
    });
    window.addEventListener("resize", update);
    update();
  });
})();

/* Contact form: the #form-msg anchor focuses the result message natively; this is a fallback
   for browsers that don't focus fragment targets. */
(function () {
  var msg = document.getElementById("form-msg");
  if (msg && location.hash === "#form-msg") {
    window.addEventListener("load", function () {
      if (document.activeElement !== msg) msg.focus();
    });
  }
})();
