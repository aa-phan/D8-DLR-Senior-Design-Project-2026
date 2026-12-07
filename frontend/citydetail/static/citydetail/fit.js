/* Fit the city page to the window. The page is laid out for a 1920 x 965 window. On any other
   size this scales the whole page by the same factor, so it fills the window without scrolling
   or browser zoom. The scale follows whichever side is tighter. It never goes below 0.5 (text
   would be unreadable) or above 1.6; past those limits the page scrolls as usual. No requests,
   no timers; it only sets body.style.zoom when the window changes size. */
(function () {
  "use strict";
  var DESIGN_W = 1920, DESIGN_H = 965, MIN = 0.5, MAX = 1.6;
  var body = document.body;
  if (!body || !("zoom" in body.style)) {
    return;
  }
  function fit() {
    var scale = Math.min(window.innerWidth / DESIGN_W, window.innerHeight / DESIGN_H);
    scale = Math.max(MIN, Math.min(MAX, scale));
    body.style.zoom = String(Math.round(scale * 1000) / 1000);
  }
  fit();
  window.addEventListener("resize", fit);
}());
