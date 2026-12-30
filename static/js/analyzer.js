"use strict";

/* AI Analyzer page: real predictions from POST /api/analyze. */

(async function initAnalyzer() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/analyzer");
  content.innerHTML = `
    <div class="page-head"><h2>AI Mood Analyzer</h2>
    <p>Type a sentence and MoodSense AI will classify its mood with the local ML model.</p></div>
    <div class="card analyzer">
      <textarea id="text" rows="4" maxlength="500" placeholder="For example: I cannot wait for my birthday"></textarea>
      <div class="counter"><span id="counter">0 / 500</span></div>
      <div class="example-row" id="examples"></div>
      <div style="display:flex;gap:.7rem;flex-wrap:wrap">
        <button class="btn primary" id="analyze" style="width:auto;margin-top:0">
          <span id="label">Analyze Mood</span><span class="spinner" id="spinner"></span>
        </button>
        <button class="btn ghost" id="clear">Clear</button>
      </div>
      <p id="error" class="error-box" role="alert"></p>

      <div class="card result-card" id="result">
        <div class="result-top">
          <span class="emoji" id="emoji"></span>
          <div><p class="caption">Predicted mood</p><h3 id="mood"></h3>
          <p class="caption">Confidence: <strong id="conf"></strong></p></div>
        </div>
        <div class="score-rows" id="scores"></div>
        <p class="note">Confidence is the model's probability that this sentence fits the winning mood — it is not a guarantee of correctness. This is a text classification prediction, not a medical or psychological diagnosis.</p>
      </div>
    </div>`;

  const EXAMPLES = [
    "I am feeling wonderful today.",
    "I cannot wait for my birthday.",
    "I miss my best friend.",
    "I am frustrated with this situation.",
    "This class is very boring."
  ];
  const examples = document.getElementById("examples");
  EXAMPLES.forEach((text) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = text.length > 34 ? text.slice(0, 33) + "…" : text;
    chip.title = text;
    chip.addEventListener("click", () => { document.getElementById("text").value = text; refreshCounter(); run(); });
    examples.appendChild(chip);
  });

  const textEl = document.getElementById("text");
  const counter = document.getElementById("counter");
  const errorBox = document.getElementById("error");
  const result = document.getElementById("result");

  function refreshCounter() { counter.textContent = `${textEl.value.length} / 500`; }

  function setError(msg) { errorBox.textContent = msg; errorBox.classList.add("show"); }
  function clearError() { errorBox.classList.remove("show"); }

  async function run() {
    clearError();
    result.classList.remove("show");
    const text = textEl.value.trim();
    if (!text) { setError("Type a sentence first."); return; }
    const btn = document.getElementById("analyze");
    const spinner = document.getElementById("spinner");
    btn.disabled = true; spinner.classList.add("show");
    try {
      const data = await moodsense.api("/api/analyze", { method: "POST", body: JSON.stringify({ text }) });
      const meta = MOODS[data.mood] || { emoji: "❔", color: "#7c5cff" };
      document.getElementById("emoji").textContent = meta.emoji;
      const moodEl = document.getElementById("mood");
      moodEl.textContent = data.mood; moodEl.style.color = meta.color;
      document.getElementById("conf").textContent = `${Math.round(data.confidence * 100)}%`;
      const scores = document.getElementById("scores");
      scores.innerHTML = "";
      for (const [mood, score] of Object.entries(data.scores)) {
        const color = (MOODS[mood] || meta).color;
        const row = document.createElement("div");
        row.className = "score-row";
        row.innerHTML = `<span>${mood}</span>
          <div class="bar"><div data-w="${Math.round(score * 100)}" style="background:${color}"></div></div>
          <span>${Math.round(score * 100)}%</span>`;
        scores.appendChild(row);
      }
      result.classList.add("show");
      requestAnimationFrame(() => {
        scores.querySelectorAll(".bar > div").forEach((bar) => { bar.style.width = `${bar.dataset.w}%`; });
      });
    } catch (err) {
      setError(err.message);
    } finally {
      btn.disabled = false; spinner.classList.remove("show");
    }
  }

  document.getElementById("analyze").addEventListener("click", run);
  document.getElementById("clear").addEventListener("click", () => {
    textEl.value = ""; refreshCounter(); clearError(); result.classList.remove("show"); textEl.focus();
  });
  textEl.addEventListener("input", refreshCounter);
  textEl.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); run(); } });
  refreshCounter();
})().catch((err) => alert("Could not load analyzer: " + err.message));
