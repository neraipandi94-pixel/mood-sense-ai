"use strict";

/* Analytics page: deeper charts over the user's stored analyses. */

(async function initAnalytics() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/analytics");
  content.innerHTML = `
    <div class="page-head"><h2>Analytics</h2>
    <p>Deeper look at your mood trends — computed from your database records.</p></div>
    <div class="grid two">
      <div class="card"><h3>Average confidence per mood</h3><div class="chart-wrap"><canvas id="conf"></canvas></div></div>
      <div class="card"><h3>Mood share</h3><div class="chart-wrap"><canvas id="share"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:1rem"><h3>Analyses over time (30 days)</h3><div class="chart-wrap"><canvas id="activity"></canvas></div></div>`;

  const stats = await moodsense.api("/api/dashboard/stats");
  const records = await moodsense.api("/api/history?sort=oldest");
  const labels = Object.keys(MOODS);

  const avgConf = labels.map((mood) => {
    const rows = records.filter((r) => r.predicted_mood === mood);
    return rows.length ? rows.reduce((sum, r) => sum + r.confidence, 0) / rows.length : 0;
  });

  Chart.defaults.color = getComputedStyle(document.body).getPropertyValue("--muted").trim() || "#a3a8cf";
  Chart.defaults.borderColor = "rgba(139,122,255,0.18)";

  new Chart(document.getElementById("conf"), {
    type: "bar",
    data: { labels, datasets: [{ label: "Average confidence", data: avgConf.map((v) => +v.toFixed(2)), backgroundColor: labels.map((m) => MOODS[m].color), borderRadius: 8 }] },
    options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 1 } } }
  });

  new Chart(document.getElementById("share"), {
    type: "polarArea",
    data: { labels, datasets: [{ data: labels.map((m) => stats.counts[m]), backgroundColor: labels.map((m) => MOODS[m].color + "cc") }] },
    options: { maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } }
  });

  new Chart(document.getElementById("activity"), {
    type: "line",
    data: {
      labels: stats.activity.map((a) => a.date.slice(5)),
      datasets: [{ label: "Analyses", data: stats.activity.map((a) => a.count), borderColor: "#4f7dff", backgroundColor: "rgba(79,125,255,.22)", fill: true, tension: 0.35 }]
    },
    options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
  });

  if (!stats.total_analyses) {
    document.querySelector(".page-head p").textContent = "No data yet — run a few analyses from the AI Analyzer page.";
  }
})().catch((err) => alert("Could not load analytics: " + err.message));
