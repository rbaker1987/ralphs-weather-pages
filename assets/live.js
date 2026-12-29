/* Live notices for the daily pages (Dec 2026).
 *
 * The pages are rebuilt once a day, so two things can't be baked in:
 *  1. Active NWS alerts. They're fetched from api.weather.gov when the page opens.
 *     If the fetch fails or there are no alerts, nothing is shown.
 *  2. A plain "Last updated" line when the page is out of date: if the visitor's date (in the page's time
 *     zone) is two or more days past the forecast date, or one day past and after
 *     10 AM, the note that render.py wrote into the page is shown.
 *
 * Settings come from data- attributes on #live, written by tools/render.py.
 * Text from the alerts is added with textContent only.
 */
(function () {
  "use strict";

  var RANK = { Warning: 0, Watch: 1 };

  function kind(event) {
    if (/Warning$/.test(event)) return "Warning";
    if (/Watch$/.test(event)) return "Watch";
    return "Advisory";
  }

  function datePartsIn(tz, when) {
    var out = {};
    new Intl.DateTimeFormat("en-US", {
      timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23"
    }).formatToParts(when).forEach(function (p) { out[p.type] = p.value; });
    return out;
  }

  /* True when a page dated forecastDate ("YYYY-MM-DD") is out of date at `now` in time zone tz. */
  function isStale(forecastDate, tz, now) {
    var p = datePartsIn(tz, now);
    var f = forecastDate.split("-");
    var days = Math.round((Date.UTC(+p.year, +p.month - 1, +p.day) - Date.UTC(+f[0], +f[1] - 1, +f[2])) / 864e5);
    return days >= 2 || (days === 1 && +p.hour >= 10);
  }

  /* "Sat 6 PM CST" style end time, in the page's time zone. */
  function untilText(iso, tz) {
    var d = new Date(iso);
    if (isNaN(d)) return "";
    var opts = { timeZone: tz, weekday: "short", hour: "numeric", timeZoneName: "short" };
    if (d.getUTCMinutes() !== 0) opts.minute = "2-digit";
    return new Intl.DateTimeFormat("en-US", opts).format(d).replace(",", "");
  }

  /* One entry per event name (the latest end time wins), warnings first, then watches. */
  function pickAlerts(json, sender) {
    var seen = {};
    ((json && json.features) || []).forEach(function (f) {
      var a = f && f.properties;
      if (!a || !a.event || a.status !== "Actual" || a.messageType === "Cancel") return;
      if (sender && (a.senderName || "").indexOf(sender) === -1) return;
      var end = a.ends || a.expires || "";
      var old = seen[a.event];
      if (!old || end > old.end) seen[a.event] = { event: a.event, end: end, kind: kind(a.event) };
    });
    return Object.keys(seen).map(function (k) { return seen[k]; }).sort(function (x, y) {
      var rx = x.kind in RANK ? RANK[x.kind] : 2, ry = y.kind in RANK ? RANK[y.kind] : 2;
      return rx - ry || (x.end < y.end ? -1 : 1);
    });
  }

  function showAlerts(box, list, tz) {
    var ul = box.querySelector(".alerts ul");
    if (!ul || !list.length) return;
    list.slice(0, 4).forEach(function (a) {
      var li = document.createElement("li");
      li.className = a.kind.toLowerCase();
      var b = document.createElement("b");
      b.textContent = a.event;
      li.appendChild(b);
      var until = a.end ? untilText(a.end, tz) : "";
      if (until) li.appendChild(document.createTextNode(" until " + until));
      ul.appendChild(li);
    });
    if (list.length > 4) {
      var more = document.createElement("li");
      more.textContent = (list.length - 4) + " more at the link below";
      ul.appendChild(more);
    }
    box.querySelector(".alerts").hidden = false;
    box.hidden = false;
  }

  function run() {
    var box = document.getElementById("live");
    if (!box || !window.Intl) return;
    var ds = box.dataset, tz = ds.tz;
    try {
      if (ds.date && isStale(ds.date, tz, new Date())) {
        box.querySelector(".stale").hidden = false;
        box.hidden = false;
      }
    } catch (e) { /* leave the note hidden */ }
    if (!ds.alerts || !window.fetch) return;
    var ctl = window.AbortController ? new AbortController() : null;
    if (ctl) setTimeout(function () { ctl.abort(); }, 10000);
    fetch(ds.alerts, { headers: { Accept: "application/geo+json" }, signal: ctl ? ctl.signal : undefined })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { showAlerts(box, pickAlerts(j, ds.sender || ""), tz); })
      .catch(function () { /* quiet: the footer still links to the NWS office */ });
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { isStale: isStale, pickAlerts: pickAlerts, untilText: untilText };
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
