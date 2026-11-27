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

  var baseline = performance.now();
  var payload = null;
  var tickTimer = null;

  function readInitialPayload() {
    var el = document.getElementById('dlr-initial-payload');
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
    setText(slot(panel, 'headline'), v.headline);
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
      amps_line: late.amps_line,
      reasons: []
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
      panel = panelFor(entry.key);
      if (!panel) {
        continue;
      }
      lateShown = panel.getAttribute('data-state') === entry.late.state;
      if (!isLateState(entry.state) && !lateShown && elapsed >= entry.late_in_s) {
        showLate(panel, entry, elapsed);
        lateShown = true;
      }
      writeAge(panel, entry, lateShown, elapsed);
    }
  }

  function scheduleTick() {
    clearTimeout(tickTimer);
    tickTimer = setTimeout(function () {
      tick();
      scheduleTick();
    }, TICK_MS);
  }

  // ---- start ---------------------------------------------------------------------------------

  payload = readInitialPayload();
  scheduleTick();

  window.DLRLive = Object.freeze({ agePhrase: agePhrase, ageWords: ageWords });
}());
