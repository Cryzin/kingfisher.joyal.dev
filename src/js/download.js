(function () {
  "use strict";
  var bar = document.getElementById("relbar");
  var apk = document.getElementById("apk");
  var get = document.getElementById("get"); // hero button: starts the download once a release exists
  if (!bar || !apk) return;
  var notes = document.getElementById("notes");
  var older = document.getElementById("older");
  var glance = document.getElementById("glance-version");

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function size(n) {
    if (!n) return "";
    var m = n / 1048576;
    return m >= 1 ? m.toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
  }
  function fmtDate(d) {
    var t = new Date(d);
    return isNaN(t) ? esc(d) : t.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
  }

  function render(list) {
    var rel = list && list[0];
    if (!rel || !rel.file) {
      bar.innerHTML = "";
      apk.innerHTML = '<p class="empty">No release has been published yet. Check back soon.</p>';
      return;
    }
    var f = rel.file;
    if (get) { get.href = f.url; get.setAttribute("download", f.name); }
    bar.innerHTML = '<div class="relbar"><b>Version ' + esc(rel.version) + "</b><span>Released " + fmtDate(rel.date) + "</span></div>";
    apk.innerHTML =
      '<div class="btns"><a class="b p" href="' + esc(f.url) + '" download>Download APK' + (f.size ? " (" + size(f.size) + ")" : "") + "</a></div>" +
      '<div class="fmeta"><span>' + esc(f.name) + "</span>" +
      (f.sha256 ? '<span>SHA-256 <button type="button" class="copy" data-h="' + esc(f.sha256) + '">Copy</button><code>' + esc(f.sha256) + "</code></span>" : "") +
      "</div>";
    if (glance) { glance.hidden = false; glance.lastElementChild.textContent = rel.version; }
    if (rel.notes && rel.notes.length) {
      notes.innerHTML = "<b>What is new in " + esc(rel.version) + "</b><ul>" + rel.notes.map(function (n) { return "<li>" + esc(n) + "</li>"; }).join("") + "</ul>";
    }
    if (list.length > 1) {
      older.innerHTML = "Earlier versions: " + list.slice(1).map(function (r) {
        return '<a href="' + esc(r.file.url) + '">' + esc(r.version) + "</a>";
      }).join(", ");
    }
    apk.addEventListener("click", function (e) {
      var b = e.target.closest(".copy");
      if (!b) return;
      var h = b.getAttribute("data-h");
      var done = function () { b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1500); };
      if (navigator.clipboard) navigator.clipboard.writeText(h).then(done).catch(function () {});
    });
  }

  fetch("/downloads/latest.json?" + Date.now(), { cache: "no-store" })
    .then(function (r) { if (!r.ok) throw 0; return r.json(); })
    .then(function (j) { render(j.releases || []); })
    .catch(function () { render([]); });
})();
