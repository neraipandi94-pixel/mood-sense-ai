"use strict";

/* Dashboard: statistics, charts, analyses table and feedback, all from live APIs. */

(async function initDashboard() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/dashboard");
  content.innerHTML = `
    <div class="page-head">
      <h2>Welcome back, ${user.full_name.split(" ")[0]} 👋</h2>
      <p>Here is what MoodSense AI knows about your sentences so far.</p>
    </div>
    <div class="grid stats" id="stat-cards"></div>
    <div class="grid two" style="margin-top:1rem">
      <div class="card"><h3>Mood distribution</h3><div class="chart-wrap"><canvas id="doughnut"></canvas></div></div>
      <div class="card"><h3>Mood breakdown table</h3><div id="breakdown"></div></div>
    </div>
    <div class="grid two" style="margin-top:1rem">
      <div class="card"><h3>Mood frequency</h3><div class="chart-wrap"><canvas id="bar"></canvas></div></div>
      <div class="card"><h3>Activity (last 30 days)</h3><div class="chart-wrap"><canvas id="line"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:1rem">
      <h3>Recent analyses</h3>
      <p class="note">Was the prediction right? Use 👍 / 👎 to record feedback — it is stored in your database.</p>
      <div id="recent-table"></div>
    </div>`;

  const moodLabels = Object.keys(MOODS);
  let chartsReady = false;

  function pct(value) { return `${Math.round(value * 100)}%`; }

  function renderStats(stats) {
    const counts = stats.counts;
    const feedbackAccuracy = stats.feedback_total
      ? pct(stats.feedback_correct / stats.feedback_total)
      : "—";

    const cards = [
      ["Total analyses", stats.total_analyses, "#7c5cff"],
      ["Analyses today", stats.today_count, "#4f7dff"],
      ["Average confidence", stats.average_confidence == null ? "—" : pct(stats.average_confidence), "#2ecc71"],
      ["Most frequent mood", stats.most_frequent_mood || "—", "#f97316"],
      ...moodLabels.map((mood) => [`${mood} ${MOODS[mood].emoji}`, counts[mood], MOODS[mood].color]),
      ["Feedback accuracy", `${feedbackAccuracy} (${stats.feedback_correct}/${stats.feedback_total})`, "#8b5cf6"]
    ];

    document.getElementById("stat-cards").innerHTML = cards.map(([label, value, color]) => `
      <div class="card stat-card">
        <div class="accent" style="background:${color}"></div>
        <div class="stat-label">${label}</div>
        <div class="stat-value">${value}</div>
      </div>`).join("");
  }

  function renderBreakdown(stats) {
    const total = Math.max(stats.total_analyses, 1);
    document.getElementById("breakdown").innerHTML = `
      <table>
        <thead><tr><th>Mood</th><th>Count</th><th>Share</th></tr></thead>
        <tbody>
          ${moodLabels.map((mood) => `
            <tr>
              <td>${moodsense.moodBadge(mood)}</td>
              <td>${stats.counts[mood]}</td>
              <td>${pct(stats.counts[mood] / total)}</td>
            </tr>`).join("")}
        </tbody>
      </table>`;
  }

  function renderRecent(stats) {
    const holder = document.getElementById("recent-table");
    if (!stats.recent.length) {
      holder.innerHTML = `<p class="empty">No analyses yet — try the <a href="/analyzer" style="color:var(--violet)">AI Analyzer</a>.</p>`;
      return;
    }
    holder.innerHTML = `
      <table>
        <thead><tr><th>Sentence</th><th>Mood</th><th>Confidence</th><th>Date &amp; time</th><th>Feedback</th></tr></thead>
        <tbody>
          ${stats.recent.map((r) => `
            <tr>
              <td>${r.input_text.replace(/</g, "&lt;")}</td>
              <td>${moodsense.moodBadge(r.predicted_mood)}</td>
              <td>${pct(r.confidence)}</td>
              <td>${moodsense.fmtDateTime(r.created_at)}</td>
              <td class="fb-cell" data-id="${r.id}">
                ${r.feedback === null ? "" : r.feedback === 1 ? "👍 correct" : "👎 incorrect"}
                <button class="chip" data-fb="1">👍</button>
                <button class="chip" data-fb="0">👎</button>
              </td>
            </tr>`).join("")}
        </tbody>
      </table>`;
    holder.querySelectorAll("[data-fb]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.closest(".fb-cell").dataset.id;
        await moodsense.api(`/api/history/${id}/feedback`, {
          method: "POST",
          body: JSON.stringify({ correct: btn.dataset.fb === "1" })
        });
        await loadAll(true);
      });
    });
  }

  function renderCharts(stats) {
    if (chartsReady) return;
    chartsReady = true;
    Chart.defaults.color = getComputedStyle(document.body).getPropertyValue("--muted").trim() || "#a3a8cf";
    Chart.defaults.borderColor = "rgba(139,122,255,0.18)";

    new Chart(document.getElementById("doughnut"), {
      type: "doughnut",
      data: {
        labels: moodLabels,
        datasets: [{ data: moodLabels.map((m) => stats.counts[m]), backgroundColor: moodLabels.map((m) => MOODS[m].color), borderWidth: 0 }]
      },
      options: { plugins: { legend: { position: "bottom" } }, maintainAspectRatio: false }
    });

    new Chart(document.getElementById("bar"), {
      type: "bar",
      data: {
        labels: moodLabels,
        datasets: [{ label: "Count", data: moodLabels.map((m) => stats.counts[m]), backgroundColor: moodLabels.map((m) => MOODS[m].color), borderRadius: 8 }]
      },
      options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });

    new Chart(document.getElementById("line"), {
      type: "line",
      data: {
        labels: stats.activity.map((a) => a.date.slice(5)),
        datasets: [{ label: "Analyses", data: stats.activity.map((a) => a.count), borderColor: "#7c5cff", backgroundColor: "rgba(124,92,255,.25)", fill: true, tension: 0.35 }]
      },
      options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });
  }

  async function loadAll(skipCharts) {
    const stats = await moodsense.api("/api/dashboard/stats");
    renderStats(stats);
    renderBreakdown(stats);
    renderRecent(stats);
    if (!skipCharts) renderCharts(stats);
  }

  await loadAll(false);
})().catch((err) => alert("Could not load dashboard: " + err.message));
