/* MoodSense AI — shared core: API, auth, theme, shell, result rendering */
(() => {
  const TOKEN_KEY = 'moodsense_token';
  const THEME_KEY = 'moodsense_theme';
  const COLLAPSE_KEY = 'moodsense_collapsed';

  const EMOJI = {
    Happy: '😄', Joy: '😄', Love: '🥰', Excitement: '🤩', Surprise: '😲',
    Neutral: '😐', Sadness: '😢', Anger: '😠', Fear: '😨',
    Anxiety: '😰', Disgust: '🤢', Boredom: '😴',
  };
  const POSITIVE = new Set(['Happy', 'Joy', 'Love', 'Excitement']);
  const NEGATIVE = new Set(['Sadness', 'Anger', 'Fear', 'Anxiety', 'Disgust']);
  const COLORS = {
    Happy: '#2b3cff', Joy: '#2b3cff', Love: '#e06b9e', Excitement: '#f07b3f',
    Surprise: '#d99b26', Neutral: '#9e9c94', Sadness: '#6c7a89', Anger: '#d24a3c',
    Fear: '#8a6bd1', Anxiety: '#a7805c', Disgust: '#4b8f6b', Boredom: '#7c8b99',
  };

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function toast(message, type = 'info') {
    const host = $('#toast-host');
    if (!host) return;
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = message;
    host.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function alertBox(id, message, type = 'error') {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = `alert show ${type}`;
    el.innerHTML = `<p>${esc(message)}</p>`;
  }
  function clearAlert(id) {
    const el = document.getElementById(id);
    if (el) el.className = 'alert';
  }

  function getToken() { return localStorage.getItem(TOKEN_KEY); }
  function setToken(t) { localStorage.setItem(TOKEN_KEY, t); }
  function clearToken() { localStorage.removeItem(TOKEN_KEY); }

  async function api(path, { method = 'GET', body, auth = true, raw = false, headers = {} } = {}) {
    const opts = { method, headers: { ...headers } };
    if (auth && getToken()) opts.headers.Authorization = `Bearer ${getToken()}`;
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    let res;
    try {
      res = await fetch(path, opts);
    } catch {
      throw new Error('Could not reach the server. Check that the backend is running.');
    }
    if (res.status === 401 && auth && !path.includes('/auth/')) {
      clearToken();
      const next = encodeURIComponent(location.pathname + location.search);
      location.href = `/login?next=${next}`;
      throw new Error('Session expired. Please log in again.');
    }
    if (!res.ok) {
      let msg = `Request failed (${res.status})`;
      let data = null;
      try {
        data = await res.json();
        msg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data);
      } catch { /* keep default */ }
      const error = new Error(msg);
      error.status = res.status;
      error.details = data;
      throw error;
    }
    if (raw) return res;
    if (res.status === 204) return null;
    return res.json();
  }

  function applyTheme(theme) {
    document.body.classList.toggle('invert', theme === 'dark');
    localStorage.setItem(THEME_KEY, theme);
  }
  function initTheme() {
    applyTheme(localStorage.getItem(THEME_KEY) || 'light');
  }

  function setMoodBackdrop(emotion) {
    document.body.classList.remove('pos', 'neg');
    if (POSITIVE.has(emotion)) document.body.classList.add('pos');
    else if (NEGATIVE.has(emotion)) document.body.classList.add('neg');
  }

  function badge(emotion) {
    const tone = POSITIVE.has(emotion) ? 'positive' : NEGATIVE.has(emotion) ? 'negative' : 'neutral';
    return `<span class="badge ${tone}">${EMOJI[emotion] || '•'} ${esc(emotion)}</span>`;
  }

  function fmtDate(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return esc(iso);
    return d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  }

  function passwordStrength(pw) {
    const checks = {
      length: pw.length >= 8,
      letter: /[A-Za-z]/.test(pw),
      digit: /\d/.test(pw),
      symbol: /[^A-Za-z0-9]/.test(pw),
    };
    const score = Object.values(checks).filter(Boolean).length;
    const label = ['Very weak', 'Weak', 'Fair', 'Good', 'Strong'][score];
    return { score, label, checks };
  }

  function bindStrength(inputId, barId, labelId) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.addEventListener('input', () => {
      const { score, label } = passwordStrength(input.value);
      const bar = document.getElementById(barId);
      if (bar) $$('span', bar).forEach((s, i) => { s.style.background = i < score ? (score >= 4 ? '#2f7d32' : score >= 3 ? '#2b3cff' : '#b9382c') : ''; });
      const lbl = document.getElementById(labelId);
      if (lbl) lbl.textContent = input.value ? `${label} (${score}/4)` : '';
    });
  }

  const NAV_ITEMS = [
    { group: 'Workspace', items: [
      { page: 'dashboard', href: '/dashboard', icon: '◈', label: 'Overview' },
      { page: 'analyzer', href: '/analyzer', icon: '✎', label: 'Analyse Text' },
      { page: 'history', href: '/history', icon: '≡', label: 'Analysis History' },
      { page: 'analytics', href: '/analytics', icon: '▤', label: 'Mood Analytics' },
      { page: 'saved', href: '/saved', icon: '★', label: 'Saved Insights' },
    ]},
    { group: 'Account', items: [
      { page: 'profile', href: '/profile', icon: '◉', label: 'Profile' },
      { page: 'settings', href: '/settings', icon: '⚙', label: 'Settings' },
    ]},
  ];

  const PAGE_TITLES = {
    dashboard: 'Overview', analyzer: 'Analyse Text', history: 'Analysis History',
    analytics: 'Mood Analytics', saved: 'Saved Insights', profile: 'Profile',
    settings: 'Settings', result: 'Analysis Result',
  };

  async function renderShell(page, contentHtml) {
    let user;
    try { user = await api('/api/auth/me'); } catch { return; }
    const collapsed = localStorage.getItem(COLLAPSE_KEY) === '1';
    const initial = (user.full_name || user.username || 'U').trim().charAt(0).toUpperCase();
    const nav = NAV_ITEMS.map((g) => `
      <div class="section-label">${g.group}</div>
      ${g.items.map((i) => `<a class="nav-item ${i.page === page ? 'active' : ''}" href="${i.href}" title="${i.label}"><span class="icon">${i.icon}</span><span class="label">${i.label}</span></a>`).join('')}
    `).join('');
    const root = $('#app');
    root.innerHTML = `
      <div class="shell ${collapsed ? 'collapsed' : ''}" id="shell">
        <aside class="sidebar" id="sidebar">
          <a class="brand" href="/"><span class="mark">M</span><span>MoodSense AI</span></a>
          <button class="sidebar-toggle" id="sidebar-toggle" title="Toggle sidebar" aria-label="Toggle sidebar">☰</button>
          ${nav}
          <div class="whoami">${esc(user.full_name)}<br><span class="faint">@${esc(user.username)}</span></div>
          <a class="nav-item" href="#" id="logout-link"><span class="icon">↗</span><span class="label">Logout</span></a>
        </aside>
        <div>
          <header class="topbar">
            <button class="icon-btn" id="mobile-menu" aria-label="Open menu">☰</button>
            <div><div class="caption">MoodSense AI</div><h2>${PAGE_TITLES[page] || ''}</h2></div>
            <div class="spacer"></div>
            <div class="search"><input id="top-search" type="search" placeholder="Search analyses…" aria-label="Search analyses"></div>
            <button class="icon-btn" id="theme-toggle" title="Toggle theme" aria-label="Toggle theme">◐</button>
            <button class="icon-btn" id="notif-btn" title="Notifications" aria-label="Notifications">◎</button>
            <span class="avatar" title="${esc(user.full_name)}">${initial}</span>
          </header>
          <main class="content">${contentHtml}</main>
        </div>
      </div>`;

    $('#sidebar-toggle').addEventListener('click', () => {
      const sh = $('#shell');
      sh.classList.toggle('collapsed');
      localStorage.setItem(COLLAPSE_KEY, sh.classList.contains('collapsed') ? '1' : '0');
    });
    $('#mobile-menu').addEventListener('click', () => $('#sidebar').classList.toggle('mobile-open'));
    $('#theme-toggle').addEventListener('click', async () => {
      const next = document.body.classList.contains('invert') ? 'light' : 'dark';
      applyTheme(next);
      try { await api('/api/settings', { method: 'PUT', body: { theme: next } }); } catch { /* local only */ }
    });
    $('#notif-btn').addEventListener('click', () => toast('All caught up — no new notifications.'));
    $('#top-search').addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && $('#top-search').value.trim()) {
        location.href = `/history?search=${encodeURIComponent($('#top-search').value.trim())}`;
      }
    });
    $('#logout-link').addEventListener('click', async (e) => {
      e.preventDefault();
      try { await api('/api/auth/logout', { method: 'POST' }); } catch { /* ignore */ }
      clearToken();
      location.href = '/';
    });
    return user;
  }

  function renderResultCard(r, { showActions = true, showFeedback = false } = {}) {
    const conf = Math.round((r.confidence || 0) * 1000) / 10;
    const entries = Object.entries(r.emotion_probabilities || {}).sort((a, b) => b[1] - a[1]);
    const maxP = Math.max(0.01, ...entries.map((e) => e[1]));
    const intensityIdx = r.intensity === 'High' ? 3 : r.intensity === 'Medium' ? 2 : 1;
    return `
      <div class="result-card stack">
        <div class="emotion-hero">
          <div class="emotion-icon" aria-hidden="true">${EMOJI[r.primary_emotion] || '😐'}</div>
          <div>
            <div class="caption">Primary emotion</div>
            <div class="emotion-name">${esc(r.primary_emotion)}</div>
            <div class="muted tabular">${conf}% confidence${r.secondary_emotion ? ` · Secondary: ${esc(r.secondary_emotion)}` : ''}</div>
          </div>
        </div>

        ${r.uncertainty_warning ? `<div class="alert warning show"><p><strong>Uncertain estimate.</strong> Confidence is low, cues are mixed, or the text is short. Treat this result with extra care.</p></div>` : ''}

        <div class="card">
          <div class="card-header"><h3>Emotion probabilities</h3><span class="caption">${esc(r.model_name)}</span></div>
          <div class="score-rows">
            ${entries.map(([label, val]) => `
              <div class="score-row ${label === r.primary_emotion ? 'dominant' : ''}">
                <span>${EMOJI[label] || ''} ${esc(label)}</span>
                <div class="bar"><div style="width:${Math.round((val / maxP) * 100)}%;background:${COLORS[label] || '#2b3cff'}"></div></div>
                <span class="pct">${(val * 100).toFixed(1)}%</span>
              </div>`).join('')}
          </div>
        </div>

        <div class="cols-2">
          <div class="card">
            <div class="caption">Intensity</div>
            <h3 class="mt-1">${esc(r.intensity)}</h3>
            <div class="intensity-meter">${[1, 2, 3].map((i) => `<span class="${i <= intensityIdx ? 'on' : ''}"></span>`).join('')}</div>
            <p class="muted" style="font-size:.82rem">Estimated from model confidence plus lexical intensity cues (intensifiers, emphasis, emoji).</p>
            <div class="caption mt-1">Important words</div>
            <div class="mt-1">${(r.keywords || []).length ? r.keywords.map((k) => `<span class="keyword">${esc(k)}</span>`).join('') : '<span class="muted">None detected</span>'}</div>
          </div>
          <div class="card">
            <div class="caption">Recorded</div>
            <p style="margin-top:.5rem;font-size:.9rem">${fmtDate(r.created_at)}</p>
            <div class="caption mt-1">Original text</div>
            <p style="margin-top:.5rem;font-size:.95rem">“${esc(r.original_text)}”</p>
          </div>
        </div>

        <div class="card">
          <div class="caption">Explanation</div>
          <p style="margin-top:.5rem;font-size:.95rem">${esc(r.explanation)}</p>
          <div class="caption mt-1">Supportive, non-clinical suggestions</div>
          <ul class="suggestions">${(r.suggestions || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
        </div>

        <div class="disclaimer">
          <strong>Disclaimer:</strong> Predictions estimate emotional language in text using a statistical NLP model. They are not medical or psychological diagnoses and do not establish what someone actually feels. Keywords are salient vocabulary, not a causal explanation of the model.
        </div>

        ${showFeedback ? `
          <div class="card row">
            <span class="muted" style="font-size:.88rem">Was this prediction accurate?</span>
            <button class="chip ${r.feedback === 1 ? 'active' : ''}" id="fb-yes">Yes</button>
            <button class="chip ${r.feedback === 0 ? 'active' : ''}" id="fb-no">No</button>
            <span class="spacer"></span>
            <span class="caption">Analysis #${r.id}</span>
          </div>` : ''}

        ${showActions ? `
          <div class="row">
            <a class="btn sm alt" href="/analyzer">Analyse Another Sentence</a>
            <button class="btn sm" id="save-btn">${r.saved ? '★ Saved' : '☆ Save Analysis'}</button>
            <button class="btn sm alt" id="copy-btn">Copy Result</button>
            <button class="btn sm alt" id="pdf-btn">Download PDF</button>
          </div>` : ''}
      </div>`;
  }

  function bindResultActions(r) {
    const saveBtn = document.getElementById('save-btn');
    if (saveBtn) saveBtn.addEventListener('click', async () => {
      try {
        const updated = await api(`/api/history/${r.id}/save`, { method: 'PATCH', body: { saved: !r.saved } });
        r.saved = updated.saved;
        saveBtn.textContent = r.saved ? '★ Saved' : '☆ Save Analysis';
        toast(r.saved ? 'Saved to insights.' : 'Removed from saved insights.', 'success');
      } catch (e) { toast(e.message, 'error'); }
    });
    const copyBtn = document.getElementById('copy-btn');
    if (copyBtn) copyBtn.addEventListener('click', async () => {
      const text = `MoodSense AI — ${r.primary_emotion} (${(r.confidence * 100).toFixed(1)}%)\nText: ${r.original_text}\nSecondary: ${r.secondary_emotion || 'None'}\nIntensity: ${r.intensity}\nProbabilities: ${Object.entries(r.emotion_probabilities || {}).map(([k, v]) => `${k} ${(v * 100).toFixed(1)}%`).join(', ')}\nExplanation: ${r.explanation}\n\nNot a medical or psychological diagnosis.`;
      try { await navigator.clipboard.writeText(text); toast('Result copied to clipboard.', 'success'); }
      catch { toast('Clipboard unavailable in this browser.', 'error'); }
    });
    const pdfBtn = document.getElementById('pdf-btn');
    if (pdfBtn) pdfBtn.addEventListener('click', async () => {
      pdfBtn.disabled = true;
      try {
        const res = await api(`/api/analyze/${r.id}/pdf`, { raw: true });
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = `moodsense-analysis-${r.id}.pdf`;
        document.body.appendChild(a); a.click(); a.remove();
        URL.revokeObjectURL(url);
        toast('PDF downloaded.', 'success');
      } catch (e) { toast(e.message, 'error'); }
      finally { pdfBtn.disabled = false; }
    });
    const yes = document.getElementById('fb-yes');
    const no = document.getElementById('fb-no');
    for (const [el, correct] of [[yes, true], [no, false]]) {
      if (!el) continue;
      el.addEventListener('click', async () => {
        try {
          const updated = await api(`/api/history/${r.id}/feedback`, { method: 'POST', body: { correct } });
          r.feedback = updated.feedback;
          yes.classList.toggle('active', updated.feedback === 1);
          no.classList.toggle('active', updated.feedback === 0);
          toast('Thanks for the feedback.', 'success');
        } catch (e) { toast(e.message, 'error'); }
      });
    }
  }

  window.MS = {
    esc, $, $$, toast, alertBox, clearAlert, getToken, setToken, clearToken, api,
    applyTheme, initTheme, setMoodBackdrop, badge, fmtDate, passwordStrength,
    bindStrength, renderShell, renderResultCard, bindResultActions,
    EMOJI, COLORS, POSITIVE, NEGATIVE,
  };
})();
