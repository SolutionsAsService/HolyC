// Run buttons: every figure.term[data-live] gets a Run button that re-runs its code, in strict mode, in the page. Nothing is sent anywhere.
(function () {
  "use strict";
  if (!window.HolyC) return;
  var figs = document.querySelectorAll("figure.term[data-live]");
  Array.prototype.forEach.call(figs, function (f) {
    var code = f.getAttribute("data-code"), out = f.querySelector(".out code");
    var bar = document.createElement("div"); bar.className = "runrow";
    var b = document.createElement("button"); b.type = "button"; b.className = "chip runbtn"; b.textContent = "Run"; b.setAttribute("aria-label", "Run this program again");
    var st = document.createElement("span"); st.className = "hint"; st.setAttribute("role", "status");
    bar.appendChild(b); bar.appendChild(st); f.appendChild(bar);
    b.addEventListener("click", function () {
      var r;
      try { r = window.HolyC.run(code, { strict: true }); } catch (e) { r = { ok: false, out: "", error: "internal problem" }; }
      out.textContent = r.out ? r.out.replace(/\n$/, "") : "(no output)";
      st.textContent = r.ok ? "Ran in this page, " + r.steps + " steps." : "Stopped: " + r.error;
    });
  });
})();
