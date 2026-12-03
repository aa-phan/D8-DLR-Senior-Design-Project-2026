/*
 * The detail page's refresh script. Plain JavaScript, no library, no build step.
 *
 * It keeps the four detail sections current between page loads:
 *  - it asks the page's own data address for the finished sections every refresh_after_s
 *    (never faster than every 60 s), one request at a time, giving up after 10 s;
 *  - it rewrites the sections only when the server's opaque valid_time (or the finished
 *    "Details for / Details as of" line) differs from the one already shown;
 *  - it writes text and attributes only, and every word, number, time and label comes from the
 *    server. It composes nothing of its own (DATA-07) and never reads the wall clock;
 *  - Technical details is a native collapsible element whose contents are rewritten but which is
 *    never replaced, so it keeps its open or closed state across an update;
 *  - nothing moves, blinks, sounds or pops up on an update: no scroll change, no change of
 *    keyboard position, no animation.
 *
 * It mirrors the lifecycle of the shared live script (dlrcore/live.js), which it does not edit:
 * it stops asking while the tab is hidden and asks at once when the tab is seen again.
 */
(function () {
  'use strict';

  var ABORT_MS = 10000;
  var MIN_REFRESH_S = 60;
  var DEFAULT_REFRESH_S = 120;
  var COALESCE_MS = 1000;

  var root = document.querySelector('[data-detail-root]');
  if (!root) {
    return;
  }
  var url = root.getAttribute('data-detail-url');
  if (!url) {
    return;
  }

  var inFlight = null;
  var pollTimer = null;
  var refreshS = DEFAULT_REFRESH_S;
  var lastStart = null; // monotonic time the last request began (performance.now)
  var lastValid = root.getAttribute('data-detail-valid-time') || '';
  var lastTimeLine = null; // finished time line as first shown; read from the page on first use

  // ---- small DOM helpers (text and attributes only) ----------------------------------------

  function slot(name) {
    return root.querySelector('[data-detail-slot="' + name + '"]');
  }

  function section(name) {
    return root.querySelector('[data-detail-section="' + name + '"]');
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (typeof text === 'string') {
      node.textContent = text;
    }
    return node;
  }

  function withSlot(node, name) {
    node.setAttribute('data-detail-slot', name);
    return node;
  }

  function isText(value) {
    return typeof value === 'string';
  }

  // The server's marker for a missing value: a dash for the eye, words for a screen reader.
  function missingNode(missing) {
    var wrap = make('span', 'missing');
    wrap.setAttribute('title', missing.label);
    wrap.appendChild(document.createTextNode(missing.mark + ' '));
    wrap.appendChild(make('span', 'sr-only', missing.label));
    return wrap;
  }

  // ---- section bodies, built off-page and swapped in only when all four built ---------------

  function unavailableBody(data) {
    var frag = document.createDocumentFragment();
    frag.appendChild(make('p', 'section-unavailable', data.unavailable_text));
    return frag;
  }

  function driversBody(data) {
    var frag = document.createDocumentFragment();
    var d = data.drivers;
    var block;
    var list;
    var wrap;
    var i;
    if (isText(d.reason_label)) {
      block = withSlot(make('div', 'reason-block'), 'reason-block');
      block.appendChild(make('p', 'reason-label', d.reason_label));
      list = make('ul', 'reason-list');
      for (i = 0; i < d.reasons.length; i += 1) {
        list.appendChild(make('li', '', d.reasons[i]));
      }
      block.appendChild(list);
      frag.appendChild(block);
      frag.appendChild(make('p', 'weather-at-time', d.weather_label));
    }
    if (isText(d.no_weather)) {
      frag.appendChild(withSlot(make('p', 'no-weather', d.no_weather), 'no-weather'));
      return frag;
    }
    wrap = make('div', 'drivers');
    for (i = 0; i < d.rows.length; i += 1) {
      wrap.appendChild(driverRow(d.rows[i]));
    }
    frag.appendChild(wrap);
    return frag;
  }

  function driverRow(row) {
    var node = withSlot(make('div', 'driver-row'), 'driver');
    var head = make('div', 'driver-head');
    head.appendChild(make('span', 'driver-name', row.name));
    head.appendChild(withSlot(make('span', 'driver-value', row.value), 'driver-value'));
    node.appendChild(head);
    node.appendChild(make('p', 'driver-explanation', row.explanation));
    if (isText(row.note)) {
      node.appendChild(make('p', 'driver-note', row.note));
    }
    return node;
  }

  function forecastBody(data) {
    var frag = document.createDocumentFragment();
    var f = data.forecast;
    frag.appendChild(withSlot(make('p', 'forecast-line', f.line), 'forecast-line'));
    if (isText(f.percent_line)) {
      frag.appendChild(withSlot(make('p', 'forecast-percent', f.percent_line), 'forecast-percent'));
    }
    frag.appendChild(make('p', 'forecast-note', f.note));
    return frag;
  }

  function aboutBody(data) {
    var frag = document.createDocumentFragment();
    var para = withSlot(make('p', 'about-text'), 'rating-basis');
    if (isText(data.about)) {
      para.textContent = data.about;
    } else {
      para.appendChild(missingNode(data.missing));
    }
    frag.appendChild(para);
    return frag;
  }

  function technicalGroups(data) {
    var frag = document.createDocumentFragment();
    var g;
    var f;
    var group;
    var list;
    var row;
    var term;
    var value;
    for (g = 0; g < data.technical.length; g += 1) {
      group = make('div', 'technical-group');
      group.appendChild(make('p', 'technical-group-name', data.technical[g].name));
      if (isText(data.technical[g].note)) {
        group.appendChild(make('p', 'technical-group-note', data.technical[g].note));
      }
      list = make('dl');
      for (f = 0; f < data.technical[g].fields.length; f += 1) {
        row = withSlot(make('div', 'technical-row'), 'technical-field');
        row.setAttribute('data-detail-column', data.technical[g].fields[f].column);
        term = make('dt');
        term.appendChild(document.createTextNode(data.technical[g].fields[f].label + ' '));
        term.appendChild(make('span', 'technical-column', data.technical[g].fields[f].column_label));
        value = withSlot(make('dd'), 'technical-value');
        if (isText(data.technical[g].fields[f].value)) {
          value.textContent = data.technical[g].fields[f].value;
        } else {
          value.appendChild(missingNode(data.missing));
        }
        row.appendChild(term);
        row.appendChild(value);
        list.appendChild(row);
      }
      group.appendChild(list);
      frag.appendChild(group);
    }
    return frag;
  }

  // ---- swapping content in -------------------------------------------------------------------

  function timeSlot(sec) {
    return sec.querySelector('.details-time');
  }

  function setTimeLine(sec, text) {
    var node = timeSlot(sec);
    if (!node) {
      return;
    }
    if (isText(text) && text !== '') {
      node.textContent = text;
      node.removeAttribute('hidden');
    } else {
      node.textContent = '';
      node.setAttribute('hidden', '');
    }
  }

  // Everything after the section's time line is the body; replace it as a unit. The time line and
  // the body share a parent (the section, or its fold), so the swap works in either shape.
  function swapBody(sec, frag) {
    var node = timeSlot(sec);
    var host;
    if (!node) {
      return;
    }
    host = node.parentNode;
    while (node.nextSibling) {
      host.removeChild(node.nextSibling);
    }
    host.appendChild(frag);
  }

  // The collapsible element is kept: only its inner groups are replaced, so its open or closed
  // state survives. It is created only when the page was served without one.
  function swapTechnical(sec, frag, data) {
    var details = sec.querySelector('details');
    var body;
    var heading;
    if (!data.available) {
      swapBody(sec, frag);
      return;
    }
    if (details) {
      body = details.querySelector('.technical-body');
      while (body.firstChild) {
        body.removeChild(body.firstChild);
      }
      body.appendChild(frag);
      return;
    }
    heading = sec.querySelector('h2');
    details = make('details', 'technical');
    details.appendChild(make('summary', '', heading ? heading.textContent : ''));
    body = make('div', 'technical-body');
    body.appendChild(frag);
    details.appendChild(body);
    swapBody(sec, details);
  }

  // The note slot (late, or "can't refresh") follows the server on every answer, written only
  // when its text really changes so a screen reader is not told the same thing twice.
  function applyNote(data) {
    var para = slot('note');
    var text = slot('note-text');
    if (!para || !text) {
      return;
    }
    if (isText(data.note) && data.note !== '') {
      if (text.textContent !== data.note) {
        text.textContent = data.note;
      }
      para.removeAttribute('hidden');
    } else {
      if (text.textContent !== '') {
        text.textContent = '';
      }
      para.setAttribute('hidden', '');
    }
  }

  function currentTimeLine() {
    var node = slot('drivers-time');
    return node && !node.hasAttribute('hidden') ? node.textContent.trim() : '';
  }

  function applyData(data) {
    var line = isText(data.details_time) ? data.details_time : '';
    var avail = data.available;
    var bodies;
    var names = ['drivers', 'forecast', 'about', 'technical'];
    var secs = [];
    var i;
    if (lastTimeLine === null) {
      lastTimeLine = currentTimeLine();
    }
    refreshS = Math.max(MIN_REFRESH_S, data.refresh_after_s);
    applyNote(data);
    if ((data.valid_time || '') === lastValid && line === lastTimeLine) {
      return;
    }
    // Build every body first; if any build throws, nothing on the page has changed yet.
    bodies = avail
      ? [driversBody(data), forecastBody(data), aboutBody(data), technicalGroups(data)]
      : [unavailableBody(data), unavailableBody(data), unavailableBody(data), unavailableBody(data)];
    for (i = 0; i < names.length; i += 1) {
      secs.push(section(names[i]));
      if (!secs[i]) {
        return;
      }
    }
    for (i = 0; i < names.length; i += 1) {
      setTimeLine(secs[i], line);
      if (names[i] === 'technical') {
        swapTechnical(secs[i], bodies[i], data);
      } else {
        swapBody(secs[i], bodies[i]);
      }
    }
    lastValid = data.valid_time || '';
    lastTimeLine = line;
  }

  // ---- history and outlook: server-finished markup, swapped only when its change value moves ---
  //
  // The two sections arrive as finished markup (autoescaped server templates). Before any of it
  // touches the page it is parsed into an inert document and checked; one refused or malformed
  // piece leaves the page and the stored change value alone, so the next poll tries again.
  // Only the children of the body regions are replaced: the section, the window switch and the
  // "Show as table" element stay, so the disclosure keeps its open or closed state.

  var BANNED_TAGS = ['script', 'iframe', 'object', 'embed'];
  var URL_ATTRS = ['href', 'src', 'xlink:href', 'action', 'formaction'];
  var SWAPPED = 'citydetail:history-swapped';
  var SCROLLERS = ['.chart-scroll', '.table-scroll'];

  function setText(node, text) {
    if (node && node.textContent !== text) {
      node.textContent = text;
    }
  }

  function setHidden(node, hide) {
    if (!node) {
      return;
    }
    if (hide && !node.hasAttribute('hidden')) {
      node.setAttribute('hidden', '');
    } else if (!hide && node.hasAttribute('hidden')) {
      node.removeAttribute('hidden');
    }
  }

  // The markup as a fragment of imported nodes, or null when anything in it is refused.
  function parseMarkup(markup) {
    var doc;
    var all;
    var el;
    var attr;
    var name;
    var kids;
    var frag;
    var i;
    var j;
    if (!isText(markup)) {
      return null;
    }
    doc = new DOMParser().parseFromString(markup, 'text/html');
    if (doc.head.children.length > 0) {
      return null;
    }
    all = doc.getElementsByTagName('*');
    for (i = 0; i < all.length; i += 1) {
      el = all[i];
      if (BANNED_TAGS.indexOf(el.localName.toLowerCase()) !== -1) {
        return null;
      }
      for (j = 0; j < el.attributes.length; j += 1) {
        attr = el.attributes[j];
        name = attr.name.toLowerCase();
        if (name.indexOf('on') === 0) {
          return null;
        }
        if (URL_ATTRS.indexOf(name) !== -1 &&
            attr.value.replace(/[\s\u0000-\u001f]+/g, '').toLowerCase().indexOf('javascript:') === 0) {
          return null;
        }
      }
    }
    frag = document.createDocumentFragment();
    kids = doc.body.childNodes;
    for (i = 0; i < kids.length; i += 1) {
      frag.appendChild(document.importNode(kids[i], true));
    }
    return frag;
  }

  // A wide chart or table that was slid sideways keeps its place through a swap.
  function remember(region) {
    return SCROLLERS.map(function (selector) {
      var node = region.querySelector(selector);
      return node ? node.scrollLeft : 0;
    });
  }

  function restore(region, saved) {
    SCROLLERS.forEach(function (selector, index) {
      var node = region.querySelector(selector);
      if (node && saved[index]) {
        node.scrollLeft = saved[index];
      }
    });
  }

  // pairs: [[region, markup], ...]. Every piece is built and checked first; true when swapped.
  function swapRegions(pairs) {
    var frags = [];
    var saved = [];
    var i;
    for (i = 0; i < pairs.length; i += 1) {
      if (!pairs[i][0]) {
        return false;
      }
      frags.push(parseMarkup(pairs[i][1]));
      if (!frags[i]) {
        return false;
      }
    }
    for (i = 0; i < pairs.length; i += 1) {
      saved.push(remember(pairs[i][0]));
      pairs[i][0].replaceChildren(frags[i]);
      restore(pairs[i][0], saved[i]);
    }
    return true;
  }

  // The reader is inside the chart or table, or the pointer is over either: wait a poll.
  function inUse(body, tables) {
    var active = document.activeElement;
    return !!(active && (body.contains(active) || tables.contains(active))) ||
      body.matches(':hover') || tables.matches(':hover');
  }

  function maybeText(value) {
    return value === null || isText(value);
  }

  function validHistory(h) {
    return !!(h && typeof h === 'object' && isText(h.change) && maybeText(h.time_line) &&
      h.captions && typeof h.captions === 'object' &&
      typeof h.switch_hidden === 'boolean' && typeof h.tables_hidden === 'boolean' &&
      (h.fragments === null || (h.fragments && isText(h.fragments.body) &&
        isText(h.fragments.tables))));
  }

  function validOutlook(o) {
    return !!(o && typeof o === 'object' && isText(o.change) && maybeText(o.time_line) &&
      typeof o.label_hidden === 'boolean' && maybeText(o.notice) &&
      (o.fragments === null || (o.fragments && isText(o.fragments.body))));
  }

  // The captions sit outside the swapped region: written as text, made when the page was served
  // without them, taken away when the server sends none. True when one was made.
  function syncCaptions(sec, captions, before) {
    var nodes = sec.querySelectorAll('[data-detail-slot="history-caption"]');
    var have = {};
    var made = false;
    var key;
    var node;
    var i;
    for (i = 0; i < nodes.length; i += 1) {
      key = nodes[i].getAttribute('data-history-window');
      if (isText(captions[key])) {
        setText(nodes[i], captions[key]);
        have[key] = true;
      } else {
        sec.removeChild(nodes[i]);
      }
    }
    Object.keys(captions).forEach(function (name) {
      if (!isText(captions[name]) || have[name]) {
        return;
      }
      node = withSlot(make('p', 'history-caption', captions[name]), 'history-caption');
      node.setAttribute('data-history-window', name);
      node.setAttribute('hidden', '');
      sec.insertBefore(node, before);
      made = true;
    });
    return made;
  }

  function applyHistory(h) {
    var sec = section('history');
    var body;
    var tables;
    var made;
    var swapped = false;
    if (!sec || !validHistory(h)) {
      return;
    }
    body = sec.querySelector('[data-history-body]');
    tables = sec.querySelector('[data-history-tables]');
    setText(sec.querySelector('.details-time'), isText(h.time_line) ? h.time_line : '');
    setHidden(sec.querySelector('.details-time'), !isText(h.time_line) || h.time_line === '');
    setHidden(sec.querySelector('[data-history-switch]'), h.switch_hidden);
    setHidden(sec.querySelector('details.chart-table'), h.tables_hidden);
    made = body ? syncCaptions(sec, h.captions, body) : false;
    if (h.fragments && body && tables && h.change !== sec.getAttribute('data-history-change') &&
        !inUse(body, tables)) {
      swapped = swapRegions([[body, h.fragments.body], [tables, h.fragments.tables]]);
      if (swapped) {
        sec.setAttribute('data-history-change', h.change);
      }
    }
    if (swapped || made) {
      sec.dispatchEvent(new CustomEvent(SWAPPED, { bubbles: true }));
    }
  }

  function applyOutlook(o) {
    var sec = section('outlook');
    var note;
    var has;
    if (!sec || !validOutlook(o)) {
      return;
    }
    setText(sec.querySelector('[data-detail-slot="outlook-time"]'), isText(o.time_line) ? o.time_line : '');
    setHidden(sec.querySelector('[data-detail-slot="outlook-label"]'), o.label_hidden);
    note = sec.querySelector('[data-detail-slot="outlook-notice"] .note');
    has = isText(o.notice) && o.notice !== '';
    setText(sec.querySelector('[data-detail-slot="outlook-notice-text"]'), has ? o.notice : '');
    setHidden(note, !has);
    if (o.fragments && o.change !== sec.getAttribute('data-outlook-change') &&
        swapRegions([[sec.querySelector('[data-outlook-body]'), o.fragments.body]])) {
      sec.setAttribute('data-outlook-change', o.change);
    }
  }

  // Each section is applied on its own and neither can stop the other or the poller.
  function applySections(data) {
    try {
      applyHistory(data.history);
    } catch (ignored) {
      // The page keeps what it has; the next poll tries again.
    }
    try {
      applyOutlook(data.outlook);
    } catch (ignored) {
      // Same: nothing was half-written, because every piece is built before the page is touched.
    }
  }

  // ---- the answer must have the shape the server promises ------------------------------------
  // The history and outlook blocks are optional here: a missing or malformed block is skipped by
  // its own check above and never blocks the four Phase 1 sections.

  function validAnswer(data) {
    var d;
    if (!data || typeof data !== 'object' || data.schema !== 1) {
      return false;
    }
    if (typeof data.refresh_after_s !== 'number' || !isFinite(data.refresh_after_s)) {
      return false;
    }
    if (typeof data.available !== 'boolean') {
      return false;
    }
    if (data.valid_time !== null && !isText(data.valid_time)) {
      return false;
    }
    if (!data.missing || !isText(data.missing.mark) || !isText(data.missing.label)) {
      return false;
    }
    if (!data.available) {
      return isText(data.unavailable_text);
    }
    d = data.drivers;
    return !!(d && Array.isArray(d.reasons) && Array.isArray(d.rows) && data.forecast &&
      isText(data.forecast.line) && isText(data.forecast.note) && Array.isArray(data.technical));
  }

  // ---- one request at a time ----------------------------------------------------------------

  // Any failure (network, status, bad answer, no answer in 10 s) keeps every value on the page
  // and is silent; the shared script owns the page-wide banner. Resolves true on success.
  function fetchOnce() {
    var controller;
    var abortTimer;
    if (inFlight) {
      return inFlight;
    }
    controller = new AbortController();
    abortTimer = setTimeout(function () {
      controller.abort();
    }, ABORT_MS);
    lastStart = performance.now();
    inFlight = fetch(url, {
      cache: 'no-store',
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
      signal: controller.signal
    }).then(function (response) {
      if (!response.ok) {
        throw new Error('status');
      }
      return response.json();
    }).then(function (data) {
      if (!validAnswer(data)) {
        throw new Error('shape');
      }
      applyData(data);
      applySections(data);
      return true;
    }).catch(function () {
      // This handler never throws, so the cleanup below always runs and polling goes on.
      return false;
    }).then(function (ok) {
      clearTimeout(abortTimer);
      inFlight = null;
      return ok;
    });
    return inFlight;
  }

  // The next request: a chained timer, never faster than every 60 s, never while the tab is
  // hidden, and never overlapping a request still in flight.
  function schedule() {
    clearTimeout(pollTimer);
    if (document.visibilityState === 'hidden') {
      return;
    }
    pollTimer = setTimeout(function () {
      fetchOnce().then(schedule);
    }, Math.max(MIN_REFRESH_S, refreshS) * 1000);
  }

  // ---- hidden tab, and a page seen again ----------------------------------------------------

  // A tab shown again and a restored page can both fire within the same moment; the second
  // event joins the request already made instead of starting another.
  function resume() {
    clearTimeout(pollTimer);
    if (lastStart !== null && inFlight === null && performance.now() - lastStart < COALESCE_MS) {
      schedule();
      return;
    }
    fetchOnce().then(schedule);
  }

  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') {
      clearTimeout(pollTimer);
      return;
    }
    resume();
  });

  window.addEventListener('pageshow', function (event) {
    if (event.persisted) {
      resume();
    }
  });

  // ---- start --------------------------------------------------------------------------------

  if (document.visibilityState !== 'hidden') {
    schedule();
  }
}());
