/* DebtToDream Planner - Developer: Syed Abue Tayeb Al-Zeyed
   Reads chart data from <script type="application/json"> blocks (no inline JavaScript). */
(function () {
  "use strict";
  if (typeof Chart === "undefined") { return; }
  var BRAND = "#3B82F6", GOLD = "#8B5CF6", PINK = "#EC4899", GREEN = "#10B981";
  var PALETTE = ["#3B82F6", "#EC4899", "#8B5CF6", "#14B8A6", "#F87171", "#F59E0B", "#6366F1", "#10B981", "#F472B6", "#0EA5E9", "#A78BFA", "#FB923C"];
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#64748B";
  Chart.defaults.maintainAspectRatio = false;
  function data(id) { var el = document.getElementById(id); if (!el) { return null; } try { return JSON.parse(el.textContent); } catch (e) { return null; } }
  function money(sym) { return function (v) { return sym + Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 }); }; }
  function el(id) { return document.getElementById(id); }
  function projection(canvas, labels, snow, aval, sym) {
    new Chart(canvas, { type: "line", data: { labels: labels, datasets: [
      { label: "Snowball", data: snow, borderColor: "#EA580C", backgroundColor: "rgba(234, 88, 12, 0.10)", borderDash: [6, 4], fill: true, tension: .25, pointRadius: 0, borderWidth: 2.5 },
      { label: "Avalanche", data: aval, borderColor: "#059669", backgroundColor: "rgba(5, 150, 105, 0.10)", fill: true, tension: .25, pointRadius: 0, borderWidth: 2.5 }] },
      options: { interaction: { mode: "index", intersect: false }, plugins: { legend: { position: "bottom" },
        tooltip: { callbacks: { title: function (i) { return "Month " + i[0].label; }, label: function (c) { return c.dataset.label + ": " + money(sym)(c.parsed.y); } } } },
        scales: { x: { title: { display: true, text: "Months from today" }, ticks: { maxTicksLimit: 12 }, grid: { display: false } }, y: { beginAtZero: true, ticks: { callback: money(sym) } } } } });
  }
  function doughnut(canvas, labels, values, sym) {
    new Chart(canvas, { type: "doughnut", data: { labels: labels, datasets: [{ data: values, backgroundColor: PALETTE, borderWidth: 2, borderColor: "#fff" }] },
      options: { cutout: canvas.id === "budgetChart" ? "70%" : "62%", plugins: { legend: { display: canvas.id !== "budgetChart", position: "right", labels: { boxWidth: 12 } }, tooltip: { callbacks: { label: function (c) { return c.label + ": " + money(sym)(c.parsed); } } } } } });
  }
  var d = data("dash-data");
  if (d && el("dashChart")) { projection(el("dashChart"), d.labels, d.snowball, d.avalanche, d.symbol); }
  var f = data("fin-data");
  if (f && el("finChart")) {
    var point = window.innerWidth < 768 ? 2 : 4;
    new Chart(el("finChart"), { type: "line", data: { labels: f.labels, datasets: [
      { label: "Debt", data: f.debt, borderColor: BRAND, backgroundColor: BRAND, tension: .35, borderWidth: 3, pointRadius: point, pointBackgroundColor: "#fff", pointBorderColor: BRAND, pointBorderWidth: 2.5 },
      { label: "Savings", data: f.saved, borderColor: PINK, backgroundColor: PINK, tension: .35, borderWidth: 3, pointRadius: point, pointBackgroundColor: "#fff", pointBorderColor: PINK, pointBorderWidth: 2.5 }] },
      options: { interaction: { mode: "index", intersect: false }, layout: { padding: { top: 4 } },
        plugins: { legend: { position: "top", align: "end", labels: { usePointStyle: true, pointStyle: "circle", boxWidth: 8, boxHeight: 8, padding: 14 } },
          tooltip: { callbacks: { label: function (c) { return c.dataset.label + ": " + money(f.symbol)(c.parsed.y); } } } },
        scales: { y: { beginAtZero: true, ticks: { callback: money(f.symbol) }, grid: { color: "#EEF0F8" } }, x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } } } } });
  }
  var rg = data("ring-data");
  if (rg && el("payoffRing")) {
    var paid = Math.max(0, Math.min(100, Number(rg.paid) || 0));
    new Chart(el("payoffRing"), { type: "doughnut", data: { labels: ["Paid so far", "Remaining"], datasets: [
      { data: paid > 0 ? [paid, 100 - paid] : [0, 100], backgroundColor: ["#10B981", "#E8EAF3"], borderWidth: 0, borderRadius: paid > 0 && paid < 100 ? 12 : 0 }] },
      options: { cutout: "76%", plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return c.label + ": " + c.parsed + "%"; } } } } } });
  }
  var b = data("budget-data");
  if (b && el("budgetChart")) { doughnut(el("budgetChart"), b.labels, b.planned, b.symbol); }
  var c = data("charts-data");
  if (c) {
    var sym = c.symbol;
    if (el("projChart")) { projection(el("projChart"), c.projection.labels, c.projection.snowball, c.projection.avalanche, sym); }
    if (el("savingsChart")) {
      new Chart(el("savingsChart"), { type: "bar", data: { labels: c.savings.labels, datasets: [
        { label: "Saved", data: c.savings.saved, backgroundColor: "#10B981", borderRadius: 8 },
        { label: "Still to save", data: c.savings.remaining, backgroundColor: "#D1FAE5", borderRadius: 8 }] },
        options: { indexAxis: "y", plugins: { legend: { position: "bottom" } }, scales: { x: { stacked: true, ticks: { callback: money(sym) } }, y: { stacked: true, grid: { display: false } } } } });
    }
    if (el("snapChart")) {
      new Chart(el("snapChart"), { type: "line", data: { labels: c.snapshots.labels, datasets: [
        { label: "Total debt", data: c.snapshots.debt, borderColor: BRAND, backgroundColor: BRAND, tension: .3, borderWidth: 2.5 },
        { label: "Total saved", data: c.snapshots.saved, borderColor: PINK, backgroundColor: PINK, tension: .3, borderWidth: 2.5 }] },
        options: { plugins: { legend: { position: "bottom" } }, scales: { y: { beginAtZero: true, ticks: { callback: money(sym) } }, x: { grid: { display: false } } } } });
    }
    if (el("budgetChart2")) { doughnut(el("budgetChart2"), c.budget.labels, c.budget.planned, sym); }
  }
})();
