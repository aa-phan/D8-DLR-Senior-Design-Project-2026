/*
 * The rating history's small interaction script. Plain JavaScript, no library, no request, no
 * timer; it never reads the clock and composes no wording or number.
 *
 *  - the "Last 24 hours" / "Last 7 days" links switch the window in place: no request, no page
 *    load, the address is updated with replaceState and keyboard position stays on the link;
 *  - the chart is one Tab stop (the visible window's newest point); the arrow keys, Home and End
 *    move between points and Escape takes the keyboard off the chart;
 *  - when the refresh script swaps new chart markup in it announces that with a
 *    citydetail:history-swapped event, and this script re-applies the visitor's window and the
 *    one Tab stop to the new markup.
 *
 * The only place this file moves keyboard position is moveTo, and only the key handler calls it.
 */
(function () {
  'use strict';

  var section = document.querySelector('[data-detail-section="history"]');
  if (!section) {
    return;
  }

  var chosen = '24h';
  var current = section.querySelector('[data-window-link][aria-current]');
  if (current && current.getAttribute('data-window-link')) {
    chosen = current.getAttribute('data-window-link');
  }

  function setAttr(node, name, value) {
    if (node.getAttribute(name) !== value) {
      node.setAttribute(name, value);
    }
  }

  function pointsOf(svg) {
    return Array.prototype.slice.call(svg.querySelectorAll('[data-point]'));
  }

  // Every window-bound block is hidden unless it belongs to the chosen window; the link of the
  // chosen window carries aria-current; only the newest visible point is a Tab stop.
  function apply(key) {
    var marked = section.querySelectorAll('[data-history-window]');
    var links = section.querySelectorAll('[data-window-link]');
    var points = section.querySelectorAll('[data-point]');
    var charts = section.querySelectorAll('svg.history-chart');
    var visible;
    var i;
    chosen = key;
    for (i = 0; i < marked.length; i += 1) {
      if (marked[i].getAttribute('data-history-window') !== key) {
        setAttr(marked[i], 'hidden', '');
      } else if (marked[i].hasAttribute('hidden')) {
        marked[i].removeAttribute('hidden');
      }
    }
    for (i = 0; i < links.length; i += 1) {
      if (links[i].getAttribute('data-window-link') === key) {
        setAttr(links[i], 'aria-current', 'true');
      } else if (links[i].hasAttribute('aria-current')) {
        links[i].removeAttribute('aria-current');
      }
    }
    for (i = 0; i < points.length; i += 1) {
      setAttr(points[i], 'tabindex', '-1');
    }
    for (i = 0; i < charts.length; i += 1) {
      if (charts[i].getAttribute('data-history-window') === key) {
        visible = pointsOf(charts[i]);
        if (visible.length > 0) {
          setAttr(visible[visible.length - 1], 'tabindex', '0');
        }
      }
    }
  }

  // The address follows the chosen window; the parameter is built from the link's own data
  // attribute through URLSearchParams.
  function rememberInAddress(key) {
    var address = new URL(window.location.href);
    address.searchParams.set('window', key);
    window.history.replaceState(null, '', address.toString());
  }

  // The tab stop moves to the point and the keyboard goes with it; the browser scrolls the point
  // into view inside the chart wrapper.
  function moveTo(point) {
    var siblings = pointsOf(point.closest('svg'));
    var i;
    for (i = 0; i < siblings.length; i += 1) {
      setAttr(siblings[i], 'tabindex', '-1');
    }
    setAttr(point, 'tabindex', '0');
    point.focus();
  }

  function onKeydown(event) {
    var target = event.target;
    var points;
    var index;
    var next;
    if (!target || !target.hasAttribute || !target.hasAttribute('data-point')) {
      return;
    }
    if (event.key === 'Escape') {
      target.blur();
      event.preventDefault();
      return;
    }
    points = pointsOf(target.closest('svg'));
    index = points.indexOf(target);
    if (event.key === 'ArrowLeft') {
      next = points[Math.max(index - 1, 0)];
    } else if (event.key === 'ArrowRight') {
      next = points[Math.min(index + 1, points.length - 1)];
    } else if (event.key === 'Home') {
      next = points[0];
    } else if (event.key === 'End') {
      next = points[points.length - 1];
    } else {
      return;
    }
    event.preventDefault();
    moveTo(next);
  }

  function onClick(event) {
    var link = event.target && event.target.closest ? event.target.closest('[data-window-link]') : null;
    var key;
    if (!link || !section.contains(link) || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    key = link.getAttribute('data-window-link');
    if (!key) {
      return;
    }
    event.preventDefault();
    apply(key);
    rememberInAddress(key);
  }

  section.addEventListener('click', onClick);
  section.addEventListener('keydown', onKeydown);
  section.addEventListener('citydetail:history-swapped', function () {
    apply(chosen);
  });

  apply(chosen);
}());
