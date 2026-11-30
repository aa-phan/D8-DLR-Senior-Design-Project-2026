/*
 * The one browser script for the dashboard. Plain JavaScript, no library, no build step.
 *
 * It keeps the values Django rendered honest between server responses:
 *  - every card's age keeps counting from the browser's monotonic timer, measured from the
 *    last successful answer, and a card turns "Data late" at the server's relative late_in_s;
 *  - it never reads the wall clock, so a wrong desktop clock changes nothing (D-04, FRESH-02);
 *  - it writes text and attributes only, and every label, headline, amps line and banner
 *    sentence comes from the server. Its only wording of its own is the age phrase (DATA-07);
 *  - it does arithmetic on seconds and minutes only, never on rating values.
 */
(function () {
  'use strict';

  var TICK_MS = 15000;
  var ABORT_MS = 10000;
  var MIN_REFRESH_S = 60;
  var DEFAULT_REFRESH_S = 120;

  var main = document.querySelector('main[data-live-root]');
  if (!main) {
    return;
  }

  // ---- age phrases (the same algorithm as dlrcore/formatting.py) ----------------------------

  function wholeMinutes(minutes) {
    if (typeof minutes !== 'number' || !isFinite(minutes)) {
      return null;
    }
    return Math.max(0, Math.floor(minutes));
  }

  function plural(count, unit) {
    return count === 1 ? count + ' ' + unit : count + ' ' + unit + 's';
  }

  function shortSpan(m) {
    var hours;
    var rest;
    var days;
    if (m < 60) {
      return m + ' min';
    }
    if (m < 1440) {
      hours = Math.floor(m / 60);
      rest = m % 60;
      return rest === 0 ? hours + ' h' : hours + ' h ' + rest + ' min';
    }
    days = Math.floor(m / 1440);
    hours = Math.floor((m % 1440) / 60);
    return hours === 0 ? days + ' d' : days + ' d ' + hours + ' h';
  }

  function spokenSpan(m) {
    var hours;
    var rest;
    var days;
    var words;
    if (m < 60) {
      return plural(m, 'minute');
    }
    if (m < 1440) {
      hours = Math.floor(m / 60);
      rest = m % 60;
      words = plural(hours, 'hour');
      return rest === 0 ? words : words + ' ' + plural(rest, 'minute');
    }
    days = Math.floor(m / 1440);
    hours = Math.floor((m % 1440) / 60);
    words = plural(days, 'day');
    return hours === 0 ? words : words + ' ' + plural(hours, 'hour');
  }

  function agePhrase(minutes) {
    var m = wholeMinutes(minutes);
    if (m === null) {
      return null;
    }
    return m === 0 ? 'just now' : shortSpan(m) + ' ago';
  }

  function ageWords(minutes) {
    var m = wholeMinutes(minutes);
    if (m === null) {
      return null;
    }
    return m === 0 ? 'just now' : spokenSpan(m) + ' ago';
  }

  // ---- state ---------------------------------------------------------------------------------

  // The icon each state shows. These are state codes from the server, not wording.
  var ICON_FOR_STATE = {
    weather_based: 'info',
    normal_in_use: 'equal',
    below_normal: 'down',
    data_late: 'clock',
    data_unavailable: 'clock'
  };

  // The banner copy lives in server-rendered templates; the script only clones them.
  var BANNER_TEMPLATE = {
    database: 'dlr-banner-database',
    never: 'dlr-banner-never',
    server: 'dlr-banner-server'
  };

  var apiUrl = main.getAttribute('data-api-url');
  var baseline = performance.now();
  var payload = null;
  var lastGenerated = main.getAttribute('data-generated-display') || '';
  var tickTimer = null;
  var pollTimer = null;
  var inFlight = null;
  var lateOnFail = false;
  var unavailable = null;

  // The parsed text of the JSON element with this id, or null when missing or not JSON.
  function readJson(id) {
    var el = document.getElementById(id);
    if (!el) {
      return null;
    }
    try {
      return JSON.parse(el.textContent);
    } catch (error) {
      return null;
    }
  }

  function elapsedS() {
    return (performance.now() - baseline) / 1000;
  }

  function isLateState(code) {
    return code === 'data_late' || code === 'data_unavailable';
  }

  // ---- DOM writers: text and attributes only, and only when the value differs ----------------

  function slot(root, name) {
    return root.querySelector('[data-slot="' + name + '"]');
  }

  function slots(root, name) {
    return root.querySelectorAll('[data-slot="' + name + '"]');
  }

  function setText(el, text) {
    if (el && el.textContent !== text) {
      el.textContent = text;
    }
  }

  function setAttr(el, name, value) {
    if (el && el.getAttribute(name) !== value) {
      el.setAttribute(name, value);
    }
  }

  function setHidden(el, hide) {
    if (!el) {
      return;
    }
    if (hide) {
      if (!el.hasAttribute('hidden')) {
        el.setAttribute('hidden', '');
      }
    } else if (el.hasAttribute('hidden')) {
      el.removeAttribute('hidden');
    }
  }

  function setPair(valueEl, missingEl, text) {
    var has = typeof text === 'string' && text !== '';
    setText(valueEl, has ? text : '');
    setHidden(valueEl, !has);
    setHidden(missingEl, has);
  }

  function panelFor(key) {
    var panels = main.querySelectorAll('[data-city]');
    var i;
    for (i = 0; i < panels.length; i += 1) {
      if (panels[i].getAttribute('data-city') === key) {
        return panels[i];
      }
    }
    return null;
  }

  // Show one variant (a city entry, or its late variant) on a panel.
  function showVariant(panel, v) {
    var icons = panel.querySelectorAll('svg[data-icon]');
    var items = slots(panel, 'reason');
    var list = Array.isArray(v.reasons) ? v.reasons : [];
    var wanted = ICON_FOR_STATE[v.state];
    var figure;
    var hasUntil;
    var i;

    setAttr(panel, 'data-state', v.state);
    setAttr(panel, 'data-role', v.role);
    if (panel.hasAttribute('aria-busy')) {
      panel.removeAttribute('aria-busy');
    }
    setAttr(slot(panel, 'badge'), 'data-role', v.role);
    for (i = 0; i < icons.length; i += 1) {
      setHidden(icons[i], icons[i].getAttribute('data-icon') !== wanted);
    }
    setText(slot(panel, 'label'), v.label);
    figure = slot(panel, 'headline-figure');
    if (figure) {
      // Split headline: figure and words as the server split them (D-08); no words, no slot.
      setText(figure, typeof v.headline_figure === 'string' ? v.headline_figure :
          (typeof v.headline === 'string' ? v.headline : ''));
      setPair(slot(panel, 'headline-words'), null,
          typeof v.headline_words === 'string' ? v.headline_words : '');
    } else {
      setText(slot(panel, 'headline'), v.headline);
    }
    setHidden(slot(panel, 'provisional'), v.is_provisional !== true);
    hasUntil = typeof v.current_until_display === 'string';
    setText(slot(panel, 'until-time'), hasUntil ? v.current_until_display : '');
    setHidden(slot(panel, 'until'), !hasUntil);
    setPair(slot(panel, 'amps'), slot(panel, 'amps-missing'), v.amps_line);

    for (i = 0; i < items.length; i += 1) {
      setText(items[i], i < list.length ? list[i] : '');
      setHidden(items[i], i >= list.length);
    }
    setHidden(slot(panel, 'reasons-label'), list.length === 0);
    setHidden(slot(panel, 'reason-list'), list.length === 0);

    items = slots(panel, 'placeholder');
    for (i = 0; i < items.length; i += 1) {
      setHidden(items[i], true);
    }
  }

  // The age line: fixed text, "<prefix> <phrase>", or the missing-value dash.
  function writeAge(panel, entry, lateShown, elapsed) {
    var text = null;
    var prefix;
    var phrase;
    if (typeof entry.age_text === 'string') {
      text = entry.age_text;
    } else if (typeof entry.age_s === 'number') {
      prefix = lateShown ? entry.late.age_prefix : entry.age_prefix;
      phrase = agePhrase(Math.floor((entry.age_s + elapsed) / 60));
      if (typeof prefix === 'string' && phrase !== null) {
        text = prefix + ' ' + phrase;
      }
    }
    setPair(slot(panel, 'age'), slot(panel, 'age-missing'), text);
  }

  function announce(key, text) {
    var holder = slot(main, 'announcer');
    var paragraphs;
    var i;
    if (!holder) {
      return;
    }
    paragraphs = holder.querySelectorAll('[data-announce-city]');
    for (i = 0; i < paragraphs.length; i += 1) {
      if (paragraphs[i].getAttribute('data-announce-city') === key) {
        setText(paragraphs[i], text);
        return;
      }
    }
  }

  // ---- the overview summary (D-14) -----------------------------------------------------------

  // The one separator between summary parts. Every label word comes from the answer's summary.
  var SUMMARY_SEPARATOR = ' · ';

  // The (state, label) items of one summary group, or null when the group is malformed.
  function summaryItems(group) {
    var i;
    var item;
    if (!Array.isArray(group)) {
      return null;
    }
    for (i = 0; i < group.length; i += 1) {
      item = group[i];
      if (!item || typeof item.state !== 'string' || typeof item.label !== 'string') {
        return null;
      }
    }
    return group;
  }

  // The two lines from a summary block and {name, state} cards in card order: counts and names
  // only. The same rules as summary_lines in dlrcore/payload.py (shared test vectors).
  function summaryLines(summary, cards) {
    var counts = Object.create(null);
    var countItems;
    var namedItems;
    var countParts = [];
    var namedParts = [];
    var names;
    var i;
    var j;
    if (!summary || !Array.isArray(cards)) {
      return { count: '', named: '' };
    }
    countItems = summaryItems(summary.count);
    namedItems = summaryItems(summary.named);
    if (countItems === null || namedItems === null) {
      return { count: '', named: '' };
    }
    for (i = 0; i < cards.length; i += 1) {
      counts[cards[i].state] = (counts[cards[i].state] || 0) + 1;
    }
    for (i = 0; i < countItems.length; i += 1) {
      if (counts[countItems[i].state] > 0) {
        countParts.push(counts[countItems[i].state] + ' ' + countItems[i].label);
      }
    }
    for (i = 0; i < namedItems.length; i += 1) {
      names = [];
      for (j = 0; j < cards.length; j += 1) {
        if (cards[j].state === namedItems[i].state) {
          names.push(cards[j].name);
        }
      }
      if (names.length > 0) {
        namedParts.push(namedItems[i].label + ': ' + names.join(', '));
      }
    }
    return { count: countParts.join(SUMMARY_SEPARATOR), named: namedParts.join(SUMMARY_SEPARATOR) };
  }

  // The summary block of an answer when it has a usable one, else null.
  function summaryOf(p) {
    var s = p && p.summary;
    if (s && summaryItems(s.count) !== null && summaryItems(s.named) !== null) {
      return s;
    }
    return null;
  }

  // The display name of a card: the answer's own name for that city, else the card's heading.
  function cardName(source, key, panel) {
    var i;
    var heading;
    for (i = 0; i < source.cities.length; i += 1) {
      if (source.cities[i].key === key && typeof source.cities[i].name === 'string') {
        return source.cities[i].name;
      }
    }
    heading = panel.querySelector('.city-name');
    return heading ? heading.textContent : '';
  }

  // Recount both lines from each card's data-state, so a card that turned late offline is never
  // counted as current. The server's text stays while any card has no values yet. On any error
  // both lines are blanked: a count that might contradict a card is worse than none. Not a live
  // region, because each card's announcer already speaks its change (D-15).
  function renderSummary() {
    var countEl = null;
    var namedEl = null;
    var panels;
    var cards = [];
    var source;
    var summary;
    var lines;
    var key;
    var i;
    try {
      countEl = slot(main, 'summary-count');
      namedEl = slot(main, 'summary-named');
      if (!countEl || !namedEl) {
        return;
      }
      panels = main.querySelectorAll('[data-city]');
      for (i = 0; i < panels.length; i += 1) {
        if (panels[i].getAttribute('data-state') === 'loading') {
          return;
        }
      }
      summary = summaryOf(payload);
      source = payload;
      if (summary === null) {
        summary = summaryOf(unavailable);
        source = unavailable;
      }
      if (summary === null) {
        setText(countEl, '');
        setText(namedEl, '');
        return;
      }
      for (i = 0; i < panels.length; i += 1) {
        key = panels[i].getAttribute('data-city');
        cards.push({ name: cardName(source, key, panels[i]), state: panels[i].getAttribute('data-state') });
      }
      lines = summaryLines(summary, cards);
      setText(countEl, lines.count);
      setText(namedEl, lines.named);
    } catch (error) {
      try {
        setText(countEl, '');
        setText(namedEl, '');
      } catch (again) {
        return;
      }
    }
  }

  // ---- the late moment -----------------------------------------------------------------------

  // Swap a card to its Data late text. All the wording comes from the entry's late variant.
  function showLate(panel, entry, elapsed) {
    var late = entry.late;
    var words;
    var sentence = late.announce;
    showVariant(panel, {
      state: late.state,
      role: late.role,
      label: late.label,
      headline: late.headline,
      headline_figure: late.headline_figure,
      headline_words: late.headline_words,
      amps_line: late.amps_line,
      reasons: [],
      // A late card keeps its provisional mark, and shows no time it is current until.
      is_provisional: entry.is_provisional,
      current_until_display: null
    });
    if (typeof entry.age_s === 'number' && typeof late.age_prefix === 'string') {
      words = ageWords(Math.floor((entry.age_s + elapsed) / 60));
      if (words !== null) {
        sentence += ', ' + late.age_prefix.toLowerCase() + ' ' + words;
      }
    }
    announce(entry.key, sentence);
  }

  // Every 15 s: flip any card whose late moment has passed, then rewrite ages. Cities are
  // walked in the payload's fixed order, so announcements keep that order.
  function tick() {
    var elapsed;
    var i;
    var entry;
    var panel;
    var lateShown;
    if (!payload) {
      return;
    }
    elapsed = elapsedS();
    for (i = 0; i < payload.cities.length; i += 1) {
      entry = payload.cities[i];
      try {
        panel = panelFor(entry.key);
        if (!panel) {
          continue;
        }
        lateShown = panel.getAttribute('data-state') === entry.late.state;
        if (entry.unapplied ||
            (!isLateState(entry.state) && !lateShown && elapsed >= entry.late_in_s)) {
          showLate(panel, entry, elapsed);
          entry.unapplied = false;
          lateShown = true;
        }
        writeAge(panel, entry, lateShown, elapsed);
      } catch (error) {
        continue; // this card is skipped for this pass; the others still run
      }
    }
    renderSummary();
  }

  // The owner's sleep rule (plan 01-03): when the page is seen again and its immediate refresh
  // fails, every card shows its late variant until a refresh succeeds. The browser's monotonic
  // timer may not have counted a sleep, so no card is trusted to look current without an answer.
  function showAllLate() {
    var elapsed;
    var i;
    var entry;
    var panel;
    if (!payload) {
      return;
    }
    elapsed = elapsedS();
    for (i = 0; i < payload.cities.length; i += 1) {
      entry = payload.cities[i];
      try {
        panel = panelFor(entry.key);
        if (panel && panel.getAttribute('data-state') !== entry.late.state) {
          showLate(panel, entry, elapsed);
          writeAge(panel, entry, true, elapsed);
        }
      } catch (error) {
        continue; // this card is skipped for this pass; the others still run
      }
    }
    renderSummary();
  }

  // The ticker is rescheduled in a finally block, so no failure can end it (FRESH-02).
  function scheduleTick() {
    clearTimeout(tickTimer);
    if (document.visibilityState === 'hidden') {
      return;
    }
    tickTimer = setTimeout(function () {
      try {
        tick();
      } finally {
        scheduleTick();
      }
    }, TICK_MS);
  }

  // ---- banners -------------------------------------------------------------------------------

  function clearBanner() {
    var holder = slot(main, 'banner');
    while (holder && holder.firstChild) {
      holder.removeChild(holder.firstChild);
    }
  }

  // Show one banner, cloned from its server-rendered template. Only the time is written by
  // the script, and nothing changes unless the kind or the time changes.
  function showBanner(kind, time) {
    var holder = slot(main, 'banner');
    var existing;
    var template;
    var copy;
    var timeEl;
    var text = typeof time === 'string' ? time : '';
    if (!holder || !BANNER_TEMPLATE.hasOwnProperty(kind)) {
      return;
    }
    existing = holder.querySelector('.banner');
    if (existing && existing.getAttribute('data-banner') === kind) {
      setText(slot(existing, 'banner-time'), text);
      return;
    }
    template = document.getElementById(BANNER_TEMPLATE[kind]);
    if (!template || !template.content) {
      return;
    }
    clearBanner();
    copy = template.content.cloneNode(true);
    timeEl = slot(copy, 'banner-time');
    if (timeEl) {
      timeEl.textContent = text;
    }
    holder.appendChild(copy);
  }

  // The banner a successful answer asks for (the same rule as banner_for in payload.py).
  function bannerForPayload(p) {
    var database = p.database;
    if (database.never_had_data === true) {
      showBanner('never', '');
    } else if (database.reachable === false) {
      if (typeof database.last_success_display === 'string') {
        showBanner('database', database.last_success_display);
      } else {
        showBanner('never', '');
      }
    } else {
      clearBanner();
    }
  }

  // ---- refreshing in place -------------------------------------------------------------------

  function hasCity(p, key) {
    var i;
    for (i = 0; i < p.cities.length; i += 1) {
      if (p.cities[i].key === key) {
        return true;
      }
    }
    return false;
  }

  // The one check for the initial payload and every answer: schema 1, a database object, a
  // complete entry for every city, and an entry for every card on the page.
  function validPayload(p) {
    var i;
    var c;
    var panels;
    if (!p || typeof p !== 'object' || p.schema !== 1 || !Array.isArray(p.cities)) {
      return false;
    }
    if (!p.database || typeof p.database !== 'object') {
      return false;
    }
    for (i = 0; i < p.cities.length; i += 1) {
      c = p.cities[i];
      if (!c || typeof c.key !== 'string' || typeof c.state !== 'string' ||
          typeof c.label !== 'string' || typeof c.late_in_s !== 'number' ||
          !isFinite(c.late_in_s) || !c.late || typeof c.late !== 'object' ||
          typeof c.late.state !== 'string') {
        return false;
      }
    }
    panels = main.querySelectorAll('[data-city]');
    for (i = 0; i < panels.length; i += 1) {
      if (!hasCity(p, panels[i].getAttribute('data-city'))) {
        return false;
      }
    }
    return true;
  }

  // No good answer was ever applied and a fetch failed: show the server's own entry for each
  // card and announce it when the label changed. The words all come from the entry.
  function showUnavailable() {
    var i;
    var entry;
    var panel;
    var before;
    if (!unavailable) {
      return;
    }
    for (i = 0; i < unavailable.cities.length; i += 1) {
      entry = unavailable.cities[i];
      try {
        panel = panelFor(entry.key);
        if (!panel) {
          continue;
        }
        before = (slot(panel, 'label') || {}).textContent;
        showVariant(panel, entry);
        writeAge(panel, entry, false, 0);
        if (before !== entry.label) {
          announce(entry.key, entry.announce);
        }
      } catch (error) {
        continue; // this card is skipped; the others still show their entry
      }
    }
    renderSummary();
  }

  function applyEntry(panel, entry) {
    var before;
    // A rating with no time left is shown late: only an answer with late_in_s above 0
    // can put a fresh state back.
    if (!isLateState(entry.state) && !(entry.late_in_s > 0)) {
      if (panel.getAttribute('data-state') !== entry.late.state) {
        showLate(panel, entry, 0);
      }
      writeAge(panel, entry, true, 0);
      return;
    }
    before = (slot(panel, 'label') || {}).textContent;
    showVariant(panel, entry);
    writeAge(panel, entry, false, 0);
    if (before !== entry.label) {
      announce(entry.key, entry.announce);
    }
  }

  // Apply a good answer card by card (WR-05). A card that throws is marked unapplied and
  // shows its late text, now or on the next tick (WR-06), so old text never looks current.
  function applyPayload(p) {
    var i;
    var entry;
    var panel;
    for (i = 0; i < p.cities.length; i += 1) {
      entry = p.cities[i];
      panel = null;
      try {
        panel = panelFor(entry.key);
        if (panel) {
          applyEntry(panel, entry);
        }
      } catch (error) {
        entry.unapplied = true;
        try {
          showLate(panel, entry, 0);
          writeAge(panel, entry, true, 0);
        } catch (again) {
          continue;
        }
      }
    }
    baseline = performance.now();
    payload = p;
    bannerForPayload(p);
    if (typeof p.generated_display === 'string') {
      lastGenerated = p.generated_display;
    }
    renderSummary();
  }

  // One request at a time. Any failure (network, status, bad answer, no answer in 10 s) shows
  // the server banner, keeps every value and keeps ticking. Resolves true on success.
  function fetchOnce() {
    var controller;
    var abortTimer;
    if (inFlight) {
      return inFlight;
    }
    if (!apiUrl) {
      return Promise.resolve(false);
    }
    controller = new AbortController();
    abortTimer = setTimeout(function () {
      controller.abort();
    }, ABORT_MS);
    inFlight = fetch(apiUrl, {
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
      if (!validPayload(data)) {
        throw new Error('shape');
      }
      applyPayload(data);
      return true;
    }).catch(function () {
      // This handler never throws, so the cleanup below always runs and polling goes on (WR-05).
      try {
        if (payload === null) {
          // Nothing was ever shown: the banner may not claim an earlier update.
          showUnavailable();
          showBanner('never', '');
        } else {
          showBanner('server', lastGenerated);
          if (lateOnFail) {
            showAllLate();
          }
        }
      } catch (error) {
        return false;
      }
      return false;
    }).then(function (ok) {
      clearTimeout(abortTimer);
      inFlight = null;
      lateOnFail = false;
      return ok;
    });
    return inFlight;
  }

  // The next scheduled request: a chained timer, never faster than every 60 s, never while
  // the tab is hidden, and never overlapping a request still in flight.
  function refreshDelayMs() {
    var seconds = payload && payload.refresh_after_s > 0 ? payload.refresh_after_s : DEFAULT_REFRESH_S;
    return Math.max(MIN_REFRESH_S, seconds) * 1000;
  }

  function schedule() {
    clearTimeout(pollTimer);
    if (document.visibilityState === 'hidden') {
      return;
    }
    pollTimer = setTimeout(function () {
      fetchOnce().then(schedule);
    }, refreshDelayMs());
  }

  // ---- hidden tab, and a page seen again --------------------------------------------------------

  // The page can be seen again after a hidden tab, a sleep or a back-forward restore. Ages are
  // recomputed at once, the values are fetched at once, and if that fetch fails every card is
  // marked late (showAllLate). Scheduling resumes when the request settles.
  function resume() {
    clearTimeout(pollTimer);
    lateOnFail = true;
    try {
      tick();
    } finally {
      scheduleTick();
      fetchOnce().then(schedule);
    }
  }

  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') {
      clearTimeout(pollTimer);
      clearTimeout(tickTimer);
      return;
    }
    resume();
  });

  window.addEventListener('pageshow', function (event) {
    if (event.persisted) {
      resume();
    }
  });

  // ---- start ---------------------------------------------------------------------------------

  payload = readJson('dlr-initial-payload');
  if (!validPayload(payload)) {
    payload = null; // not trusted, so not aged: the start branch below fetches at once
  }
  unavailable = readJson('dlr-unavailable-payload');
  if (!validPayload(unavailable)) {
    unavailable = null;
  }
  scheduleTick();
  if (document.visibilityState !== 'hidden') {
    if (payload === null) {
      // Served in the Loading state: ask for the values at once instead of in 2 minutes.
      fetchOnce().then(schedule);
    } else {
      schedule();
    }
  }

  window.DLRLive = Object.freeze({
    agePhrase: agePhrase,
    ageWords: ageWords,
    summaryLines: summaryLines
  });
}());
