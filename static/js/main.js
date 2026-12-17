// SnipForge front-end helpers. Every page works without JavaScript;
// this file adds syntax colours, copy/download buttons and instant search.
(function () {
  "use strict";

  // Syntax highlighting (highlight.js is bundled in static/vendor/highlight)
  if (window.hljs) {
    document.querySelectorAll("pre code:not(.nohighlight)").forEach(function (el) {
      window.hljs.highlightElement(el);
    });
  }

  function confirmButton(button, text) {
    var original = button.textContent;
    button.textContent = text;
    button.classList.add("is-done");
    setTimeout(function () {
      button.textContent = original;
      button.classList.remove("is-done");
    }, 1600);
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    // Fallback for older browsers / plain http on another machine
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(area);
      ok ? resolve() : reject(new Error("copy failed"));
    });
  }

  document.addEventListener("click", function (event) {
    // Copy buttons: <button data-copy="#code-id">
    var copyBtn = event.target.closest("[data-copy]");
    if (copyBtn) {
      var source = document.querySelector(copyBtn.dataset.copy);
      if (!source) return;
      copyText(source.textContent).then(
        function () { confirmButton(copyBtn, "Copied"); },
        function () { confirmButton(copyBtn, "Press Ctrl+C"); }
      );
      return;
    }

    // Download buttons: <button data-download="#code-id" data-filename="x.py">
    var downloadBtn = event.target.closest("[data-download]");
    if (downloadBtn) {
      var codeEl = document.querySelector(downloadBtn.dataset.download);
      if (!codeEl) return;
      var blob = new Blob([codeEl.textContent], { type: "text/plain;charset=utf-8" });
      var link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = downloadBtn.dataset.filename || "snippet.txt";
      document.body.appendChild(link);
      link.click();
      setTimeout(function () { URL.revokeObjectURL(link.href); link.remove(); }, 0);
      confirmButton(downloadBtn, "Downloaded");
      return;
    }

    // Dismiss flash messages
    var dismiss = event.target.closest("[data-dismiss]");
    if (dismiss) {
      dismiss.closest(".alert").remove();
    }
  });

  // Ask before destructive actions: <form data-confirm="Delete this?">
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });

  // Instant template search on the home page (the form still works without JS)
  var liveInput = document.querySelector("[data-live-filter]");
  if (liveInput) {
    var groups = document.querySelectorAll("[data-group]");
    var emptyNote = document.querySelector("[data-live-empty]");

    liveInput.addEventListener("input", function () {
      var terms = liveInput.value.toLowerCase().split(/\s+/).filter(Boolean);
      var anyVisible = false;

      groups.forEach(function (group) {
        var visibleInGroup = 0;
        group.querySelectorAll(".template-row").forEach(function (row) {
          var haystack = row.dataset.search || "";
          var match = terms.every(function (t) { return haystack.indexOf(t) !== -1; });
          row.hidden = !match;
          if (match) visibleInGroup++;
        });
        group.hidden = visibleInGroup === 0;
        if (visibleInGroup) anyVisible = true;
      });

      if (emptyNote) emptyNote.hidden = anyVisible || groups.length === 0;
    });
  }
})();
