"use strict";

/* Mood history: search, filter, sort, delete, clear-all, CSV export. */

(async function initHistory() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/history");
  content.innerHTML = `
    <div class="page-head"><h2>Mood History</h2>
    <p>Every analysis stored for your account in the MoodSense database.</p></div>
    <div class="card">
      <div class="toolbar">
        <input id="search" placeholder="Search sentences…">
        <select id="mood-filter">
          <option value="">All moods</option>
          ${Object.keys(MOODS).map((m) => `<option value="${m}">${m}</option>`).join("")}
        </select>
        <select id="sort">
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
        </select>
        <button class="btn ghost small" id="export">⬇ Export CSV</button>
        <button class="btn danger small" id="clear-all">Clear all history</button>
      </div>
      <p id="error" class="error-box" role="alert"></p>
      <div id="table-wrap"></div>
    </div>`;

  const wrap = document.getElementById("table-wrap");
  const errorBox = document.getElementById("error");
  const search = document.getElementById("search");
  const moodFilter = document.getElementById("mood-filter");
  const sort = document.getElementById("sort");

  async function load() {
    errorBox.classList.remove("show");
    const params = new URLSearchParams({ search: search.value, mood: moodFilter.value, sort: sort.value });
    const records = await moodsense.api(`/api/history?${params}`);
    wrap.innerHTML = records.length
      ? `<table>
          <thead><tr><th>Sentence</th><th>Mood</th><th>Confidence</th><th>Date &amp; time</th><th>Feedback</th><th></th></tr></thead>
          <tbody>${records.map((r) => `
            <tr>
              <td>${r.input_text.replace(/</g, "&lt;")}</td>
              <td>${moodsense.moodBadge(r.predicted_mood)}</td>
              <td>${Math.round(r.confidence * 100)}%</td>
              <td>${moodsense.fmtDateTime(r.created_at)}</td>
              <td class="fb-cell" data-id="${r.id}">
                ${r.feedback === null || r.feedback === undefined ? "unrated" : r.feedback === 1 ? "👍 correct" : "👎 incorrect"}
                <button class="chip" data-fb="1">👍</button>
                <button class="chip" data-fb="0">👎</button>
              </td>
              <td><button class="btn ghost small" data-del="${r.id}">Delete</button></td>
            </tr>`).join("")}</tbody>
        </table>`
      : `<p class="empty">No records match your filters yet.</p>`;
    wrap.querySelectorAll("[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Delete this analysis record?")) return;
        try {
          await moodsense.api(`/api/history/${btn.dataset.del}`, { method: "DELETE" });
          load();
        } catch (err) { errorBox.textContent = err.message; errorBox.classList.add("show"); }
      });
    });
    wrap.querySelectorAll("[data-fb]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.closest(".fb-cell").dataset.id;
        try {
          await moodsense.api(`/api/history/${id}/feedback`, {
            method: "POST",
            body: JSON.stringify({ correct: btn.dataset.fb === "1" })
          });
          load();
        } catch (err) { errorBox.textContent = err.message; errorBox.classList.add("show"); }
      });
    });
  }

  document.getElementById("clear-all").addEventListener("click", async () => {
    if (!confirm("Delete ALL your analysis history? This cannot be undone.")) return;
    await moodsense.api("/api/history", { method: "DELETE" });
    load();
  });

  document.getElementById("export").addEventListener("click", async () => {
    const res = await fetch("/api/export/csv", { headers: moodsense.authHeaders() });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = "moodsense_history.csv";
    link.click();
    URL.revokeObjectURL(url);
  });

  let debounce;
  search.addEventListener("input", () => { clearTimeout(debounce); debounce = setTimeout(load, 250); });
  moodFilter.addEventListener("change", load);
  sort.addEventListener("change", load);
  await load();
})().catch((err) => alert("Could not load history: " + err.message));
