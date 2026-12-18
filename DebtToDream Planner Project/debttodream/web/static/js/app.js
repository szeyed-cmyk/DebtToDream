/* DebtToDream Planner - Developer: Syed Abue Tayeb Al-Zeyed */
(function () {
  "use strict";
  document.addEventListener("submit", function (e) {
    var form = e.target;
    var msg = form && form.getAttribute && form.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) { e.preventDefault(); }
  }, true);
  function codeText(id) {
    var el = document.getElementById(id);
    return el ? el.textContent.trim() : "";
  }
  function status(msg) {
    var s = document.getElementById("code-status");
    if (s) { s.textContent = msg; }
  }
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.className = "copy-helper";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }
  document.addEventListener("click", function (e) {
    var t = e.target && e.target.closest ? e.target.closest("[data-copy-code],[data-download-code]") : null;
    if (!t) { return; }
    var copyId = t.getAttribute("data-copy-code");
    if (copyId) {
      var text = codeText(copyId);
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { status("Copied to clipboard."); },
          function () { status(fallbackCopy(text) ? "Copied to clipboard." : "Select the code and copy it manually."); });
      } else {
        status(fallbackCopy(text) ? "Copied to clipboard." : "Select the code and copy it manually.");
      }
      return;
    }
    var box = document.getElementById(t.getAttribute("data-download-code"));
    if (!box) { return; }
    var body = "DebtToDream Planner recovery code\r\n\r\n" + box.textContent.trim() +
      "\r\n\r\nKeep this file somewhere safe. You need this code if you forget your password.\r\n";
    var url = URL.createObjectURL(new Blob([body], { type: "text/plain" }));
    var a = document.createElement("a");
    a.href = url;
    a.download = box.getAttribute("data-filename") || "debttodream-recovery-code.txt";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    status("Download started.");
  });
  var demoBlock = document.querySelector("[data-fill-demo]");
  if (demoBlock) {
    var du = document.getElementById("demo-username");
    var dp = document.getElementById("demo-password");
    var df = document.getElementById("demo-fill");
    var ds = document.getElementById("demo-submit");
    demoBlock.addEventListener("click", function () {
      if (!du || !dp || !df) { return; }
      du.value = "demo";
      dp.value = "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022";
      df.value = "1";
      demoBlock.classList.add("filled");
      [du, dp].forEach(function (el) {
        el.classList.remove("just-filled");
        void el.offsetWidth;
        el.classList.add("just-filled");
      });
      if (ds) { ds.focus(); }
    });
    [du, dp].forEach(function (el) {
      if (!el) { return; }
      el.addEventListener("input", function () {
        if (df) { df.value = ""; }
        demoBlock.classList.remove("filled");
      });
    });
  }
  if ("serviceWorker" in navigator && window.isSecureContext) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
    });
  }
})();
