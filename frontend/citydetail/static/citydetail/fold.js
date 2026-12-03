/* Wide windows only: the three reading sections start folded so the whole city fits one screen.
   The visitor opens one with its heading. Narrower windows keep them open, as the server sent
   them. No requests, no timers; it touches nothing but the open state of details[data-fold]. */
(function () {
  "use strict";
  if (!window.matchMedia || !window.matchMedia("(min-width: 1600px)").matches) {
    return;
  }
  Array.prototype.forEach.call(document.querySelectorAll("details[data-fold]"), function (fold) {
    fold.open = false;
  });
}());
