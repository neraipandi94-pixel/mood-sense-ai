/* MoodSense AI — authenticated application pages */
(() => {
  const M = window.MS;
  const { $, $$, esc, api, toast, badge, fmtDate, setMoodBackdrop, renderShell,
    renderResultCard, bindResultActions, EMOJI, COLORS } = M;
  const page = document.body.dataset.page;
  initPage();

  async function initPage() {
    if (!M.getToken()) {
      location.href = `/login?next=${encodeURIComponent(location.pathname + location.search)}`;
      return;
    }
    if (page === 'result') {
      await renderShell('result', `<div id="result-root"><div class="skeleton" style="height:120px"></div></div>`);
      return loadResult();
    }
    const html = VIEWS[page];
    if (!html) return;
    await renderShell(page, html);
    (CONTROLLERS[page] || (() => {}))();
  }

  const EMPTY = (title, sub = '') => `<div class="empty"><div class="empty-icon">◎</div><h3>${esc(title)}</h3>${sub ? `<p style="margin:.4rem auto 0;font-size:.88rem">${esc(sub)}</p>` : ''}</div>`;
  const SKELETON = `<div class="stack"><div class="skeleton" style="height:22px;width:40%"></div><div class="skeleton" style="height:14px;width:75%"></div><div class="skeleton" style="height:14px;width:60%"></div></div>`;

  const VIEWS = {
    dashboard: `
      <div class="row" style="justify-content:space-between;align-items:flex-end">
        <div><div class="caption">Your emotion workspace</div><h2 style="font-size:clamp(2rem,4vw,3.4rem);margin:6px 0 0" id="welcome">Welcome back.</h2></div>
        <a class="btn sm" href="/analyzer">New analysis →</a>
      </div>
      <div class="cols-4 mt-2" id="stats">${'<div class="card stat-card"><div class="skeleton" style="height:12px;width:55%"></div><div class="skeleton mt-1" style="height:32px;width:70%"></div></div>'.repeat(4)}</div>
      <div class="cols-2 mt-2">
        <div class="card">
          <div class="card-header"><h3>Last 7 days</h3><span class="caption">Emotion distribution</span></div>
          <div class="chart-wrap"><canvas id="chart-weekly"></canvas></div>
          <div id="chart-weekly-empty"></div>
        </div>
        <div class="card">
          <div class="card-header"><h3>Quick analysis</h3><a href="/analyzer" class="caption" style="color:var(--hot)">Full analyzer →</a></div>
          <textarea id="quick-text" class="input-line" style="min-height:96px;font-size:1.2rem" placeholder="Type a sentence to analyse…"></textarea>
          <div class="row mt-1"><button class="btn sm" id="quick-btn">Analyse sentence <span class="spinner" id="quick-spin"></span></button><span class="caption">Real model, saved to your history</span></div>
          <div id="quick-result" aria-live="polite" class="mt-1"></div>
        </div>
      </div>
      <div class="card mt-2">
        <div class="card-header"><h3>Recent analyses</h3><a class="btn sm alt" href="/history">View all</a></div>
        <div id="recent">${SKELETON}</div>
      </div>`,

    analyzer: `
      <h2 style="font-size:clamp(2rem,5vw,3.8rem)">How does your sentence feel?</h2>
      <p>Real NLP emotion classification, not a word list. Results are saved privately to your account.</p>
      <div class="card mt-2">
        <textarea id="t" class="input-line" aria-label="Your sentence" placeholder="Type here, e.g. I am extremely happy today."></textarea>
        <div class="row mt-1">
          <button class="btn sm" id="analyze-btn">Analyse <span class="spinner" id="analyze-spin"></span></button>
          <span class="caption">Ctrl / ⌘ + Enter to submit · Max 1000 characters</span>
        </div>
        <div class="row mt-1" id="examples">
          <span class="caption">Try:</span>
          ${[
            'I am extremely happy today.',
            'I lost something very important to me.',
            'I am angry about what happened.',
            'I am afraid of tomorrow.',
            'Wow, this is unbelievable!',
            'I love spending time with my family.',
            'Today was an ordinary day.',
            'I feel completely exhausted and bored.',
          ].map((s) => `<button class="chip example" data-text="${esc(s)}">${esc(s.length > 42 ? s.slice(0, 42) + '…' : s)}</button>`).join('')}
        </div>
      </div>
      <div class="mt-2" id="result-area" aria-live="polite"></div>`,

    history: historyView(false),
    saved: historyView(true),

    analytics: `
      <div class="row" style="justify-content:space-between;align-items:flex-end">
        <div><div class="caption">Accurate database aggregations</div><h2 style="font-size:clamp(2rem,4vw,3.2rem);margin:6px 0 0">Mood Analytics</h2></div>
        <form class="toolbar" id="range-form">
          <label for="start" style="margin:0">From</label><input type="date" id="start">
          <label for="end" style="margin:0">To</label><input type="date" id="end">
          <button class="btn sm" type="submit">Apply</button>
          <button class="btn sm alt" type="button" id="range-reset">Reset</button>
        </form>
      </div>
      <p id="analytics-status" class="caption mt-1"></p>
      <div class="cols-2 mt-2">
        <div class="card"><div class="card-header"><h3>Daily emotion distribution</h3></div><div class="chart-wrap tall"><canvas id="ch-daily"></canvas></div><div id="empty-daily"></div></div>
        <div class="card"><div class="card-header"><h3>Weekly trends</h3></div><div class="chart-wrap tall"><canvas id="ch-weekly"></canvas></div><div id="empty-weekly"></div></div>
        <div class="card"><div class="card-header"><h3>Monthly trends</h3></div><div class="chart-wrap tall"><canvas id="ch-monthly"></canvas></div><div id="empty-monthly"></div></div>
        <div class="card"><div class="card-header"><h3>Category distribution</h3></div><div class="chart-wrap tall"><canvas id="ch-category"></canvas></div><div id="empty-category"></div></div>
        <div class="card"><div class="card-header"><h3>Total analyses over time</h3></div><div class="chart-wrap"><canvas id="ch-total"></canvas></div><div id="empty-total"></div></div>
        <div class="card"><div class="card-header"><h3>Confidence distribution</h3></div><div class="chart-wrap"><canvas id="ch-confidence"></canvas></div><div id="empty-confidence"></div></div>
      </div>`,

    profile: `
      <div class="caption">Your account</div>
      <h2 style="font-size:clamp(2rem,4vw,3.2rem);margin:6px 0 0">Profile</h2>
      <div class="cols-2 mt-2">
        <div class="card">
          <div class="card-header"><h3>Account details</h3></div>
          <form id="profile-form" novalidate>
            <label for="full_name">Full name</label><input id="full_name" required>
            <label for="username">Username</label><input id="username" disabled>
            <label for="email">Email</label><input id="email" type="email" required>
            <div class="alert" id="profile-alert"></div>
            <button class="btn sm mt-1" type="submit">Save changes</button>
          </form>
        </div>
        <div class="stack">
          <div class="card">
            <div class="card-header"><h3>Change password</h3></div>
            <form id="pw-form" novalidate>
              <label for="current_password">Current password</label><input id="current_password" type="password" autocomplete="current-password">
              <label for="new_password">New password</label><input id="new_password" type="password" autocomplete="new-password">
              <div class="strength"><div class="strength-bar" id="strength-bar"><span></span><span></span><span></span><span></span></div><div class="strength-label" id="strength-label"></div></div>
              <label for="confirm_new_password">Confirm new password</label><input id="confirm_new_password" type="password" autocomplete="new-password">
              <div class="alert" id="pw-alert"></div>
              <button class="btn sm mt-1" type="submit">Update password</button>
            </form>
          </div>
          <div class="card">
            <div class="card-header"><h3>Danger zone</h3></div>
            <p style="font-size:.86rem">Deleting your account permanently removes your profile and every stored analysis.</p>
            <button class="btn sm danger mt-1" id="delete-account">Delete my account</button>
          </div>
        </div>
      </div>`,

    settings: `
      <div class="caption">Preferences</div>
      <h2 style="font-size:clamp(2rem,4vw,3.2rem);margin:6px 0 0">Settings</h2>
      <div class="cols-2 mt-2">
        <div class="card">
          <div class="card-header"><h3>Appearance & language</h3></div>
          <form id="settings-form">
            <label for="theme">Theme</label>
            <select id="theme"><option value="light">Editorial light</option><option value="dark">Inverted ink</option></select>
            <label for="language">Language</label>
            <select id="language"><option value="en">English</option><option value="es">Español</option><option value="fr">Français</option><option value="de">Deutsch</option></select>
            <label for="sidebar-collapse">Sidebar</label>
            <select id="sidebar-collapse"><option value="0">Expanded</option><option value="1">Collapsed</option></select>
            <div class="alert" id="settings-alert"></div>
            <button class="btn sm mt-1" type="submit">Save settings</button>
          </form>
        </div>
        <div class="stack">
          <div class="card">
            <div class="card-header"><h3>Notifications</h3></div>
            <label class="check-row"><input type="checkbox" id="n-insights"> New emotional insights & summaries</label>
            <label class="check-row"><input type="checkbox" id="n-product"> Product updates and tips</label>
            <button class="btn sm mt-1" id="save-notif">Save notifications</button>
          </div>
          <div class="card">
            <div class="card-header"><h3>AI model</h3></div>
            <div id="model-info">${SKELETON}</div>
          </div>
        </div>
      </div>`,
  };

  function historyView(onlySaved) {
    return `
      <div class="row" style="justify-content:space-between;align-items:flex-end">
        <div><div class="caption">${onlySaved ? 'Bookmarked results' : 'Every authenticated analysis'}</div>
        <h2 style="font-size:clamp(2rem,4vw,3.2rem);margin:6px 0 0">${onlySaved ? 'Saved Insights' : 'Analysis History'}</h2></div>
        <div class="row"><a class="btn sm alt" href="/export/csv" id="csv-link">Export CSV</a><button class="btn sm danger" id="delete-all">Delete all</button></div>
      </div>
      <div class="card mt-2">
        <div class="toolbar">
          <input type="search" id="h-search" class="grow" placeholder="Search sentences…" aria-label="Search sentences">
          <select id="h-emotion" aria-label="Filter by emotion"><option value="">All emotions</option></select>
          <select id="h-sort" aria-label="Sort order"><option value="newest">Newest first</option><option value="oldest">Oldest first</option></select>
          <select id="h-size" aria-label="Page size"><option value="10">10 / page</option><option value="25">25 / page</option><option value="50">50 / page</option></select>
        </div>
        <div class="divider"></div>
        <div id="history-body">${SKELETON}</div>
        <div id="pagination"></div>
      </div>`;
  }

  // ---------- Chart helper ----------
  const charts = {};
  function chart(id, config) {
    const el = document.getElementById(id);
    if (!el || typeof window.Chart === 'undefined') return;
    if (charts[id]) charts[id].destroy();
    window.Chart.defaults.font.family = '"Bricolage Grotesque", system-ui, sans-serif';
    window.Chart.defaults.color = getComputedStyle(document.body).getPropertyValue('--mut').trim() || '#62615c';
    window.Chart.defaults.borderColor = getComputedStyle(document.body).getPropertyValue('--line').trim() || '#cbc9c1';
    charts[id] = new window.Chart(el, config);
  }
  function chartEmpty(id, empty) {
    const el = document.getElementById(id);
    const box = document.getElementById(`empty-${id.replace('ch-', '')}`);
    if (!el || !box) return;
    el.style.display = empty ? 'none' : 'block';
    box.innerHTML = empty ? EMPTY('No data in this range', 'Analyse some sentences to see real charts.') : '';
  }

  // ---------- Dashboard ----------
  async function dashboard() {
    const user = await api('/api/auth/me');
    $('#welcome').textContent = `Welcome, ${user.full_name.split(' ')[0]}.`;
    try {
      const o = await api('/api/analytics/overview');
      const most = o.most_detected_emotion ? `${EMOJI[o.most_detected_emotion] || ''} ${o.most_detected_emotion}` : '—';
      $('#stats').innerHTML = [
        ['Total analyses', o.total_analyses, `${o.analyses_today} today · ${o.saved_count} saved`, '#2b3cff'],
        ['Most detected emotion', most, 'Across all your analyses', '#e06b9e'],
        ['Average confidence', o.average_confidence == null ? '—' : `${(o.average_confidence * 100).toFixed(1)}%`, 'Model probability of primary label', '#4b8f6b'],
        ['Recent analyses', (o.recent_analyses || []).length, 'Latest 6 records', '#d99b26'],
      ].map(([label, value, sub, color]) => `
        <div class="card stat-card" style="--accent:${color}">
          <div class="stat-label">${esc(label)}</div>
          <div class="stat-value">${esc(value)}</div>
          <div class="stat-sub">${esc(sub)}</div>
        </div>`).join('');

      const labels = Object.keys(o.weekly_emotion_distribution || {});
      const values = Object.values(o.weekly_emotion_distribution || {});
      chartEmpty('chart-weekly', !labels.length);
      if (labels.length) chart('chart-weekly', {
        type: 'doughnut',
        data: { labels, datasets: [{ data: values, backgroundColor: labels.map((l) => COLORS[l] || '#2b3cff'), borderWidth: 0 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } },
      });

      $('#recent').innerHTML = (o.recent_analyses || []).length ? `
        <div class="table-wrap"><table><thead><tr><th>Date</th><th>Emotion</th><th>Sentence</th><th>Confidence</th><th></th></tr></thead><tbody>
        ${o.recent_analyses.map((r) => `<tr>
          <td class="muted tabular">${fmtDate(r.created_at)}</td>
          <td>${badge(r.primary_emotion)}</td>
          <td class="td-clip">“${esc(r.original_text)}”</td>
          <td class="tabular">${(r.confidence * 100).toFixed(1)}%</td>
          <td><a class="btn sm alt" href="/result?id=${r.id}">Open</a></td>
        </tr>`).join('')}
        </tbody></table></div>` : EMPTY('No analyses yet', 'Head to Analyse Text to get started.');
    } catch (e) { toast(e.message, 'error'); }

    $('#quick-btn').addEventListener('click', async () => {
      const text = $('#quick-text').value.trim();
      if (!text) { toast('Type a sentence first.', 'error'); return; }
      const btn = $('#quick-btn'); const spin = $('#quick-spin');
      btn.disabled = true; spin.classList.add('show');
      $('#quick-result').innerHTML = '<div class="skeleton" style="height:80px"></div>';
      try {
        const r = await api('/api/analyze', { method: 'POST', body: { text } });
        setMoodBackdrop(r.primary_emotion);
        $('#quick-result').innerHTML = `
          <div class="emotion-hero" style="margin-top:.6rem">
            <div class="emotion-icon">${EMOJI[r.primary_emotion] || '😐'}</div>
            <div><div class="caption">Primary emotion</div><div style="font-size:1.5rem;font-weight:800">${esc(r.primary_emotion)}</div>
            <div class="muted tabular">${(r.confidence * 100).toFixed(1)}% confidence · ${esc(r.intensity)} intensity</div></div>
            <div class="spacer"></div><a class="btn sm" href="/result?id=${r.id}">Full result →</a>
          </div>`;
        $('#quick-text').value = '';
        toast('Analysis saved to your history.', 'success');
      } catch (e) { $('#quick-result').innerHTML = ''; toast(e.message, 'error'); }
      finally { btn.disabled = false; spin.classList.remove('show'); }
    });
  }

  // ---------- Analyzer ----------
  function analyzer() {
    const submit = async () => {
      const text = $('#t').value.trim();
      if (!text) { toast('Type a sentence first.', 'error'); return; }
      const btn = $('#analyze-btn'); const spin = $('#analyze-spin');
      btn.disabled = true; spin.classList.add('show');
      $('#result-area').innerHTML = '<div class="card">' + SKELETON + '</div>';
      try {
        const r = await api('/api/analyze', { method: 'POST', body: { text } });
        setMoodBackdrop(r.primary_emotion);
        $('#result-area').innerHTML = renderResultCard(r);
        bindResultActions(r);
        toast(`Detected ${r.primary_emotion} (${(r.confidence * 100).toFixed(1)}%).`, 'success');
      } catch (e) {
        $('#result-area').innerHTML = `<div class="alert error show"><p>${esc(e.message)}</p></div>`;
      } finally { btn.disabled = false; spin.classList.remove('show'); }
    };
    $('#analyze-btn').addEventListener('click', submit);
    $('#t').addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') submit();
    });
    $$('.example').forEach((chip) => chip.addEventListener('click', () => {
      $('#t').value = chip.dataset.text;
      $('#t').focus();
    }));
    const prefill = new URLSearchParams(location.search).get('text');
    if (prefill) $('#t').value = prefill;
  }

  // ---------- History / Saved ----------
  async function history(onlySaved) {
    const state = { page: 1, pageSize: 10, search: new URLSearchParams(location.search).get('search') || '', emotion: '', sort: 'newest' };
    if (state.search) $('#h-search').value = state.search;
    try {
      const dist = await api('/api/analytics/distribution');
      const labels = [...new Set([...Object.keys(EMOJI), ...(dist.labels || [])])].sort();
      $('#h-emotion').innerHTML = '<option value="">All emotions</option>' + labels.map((l) => `<option value="${esc(l)}">${EMOJI[l] || ''} ${esc(l)}</option>`).join('');
    } catch { /* keep defaults */ }

    const load = async () => {
      $('#history-body').innerHTML = SKELETON;
      const q = new URLSearchParams({
        page: state.page, page_size: state.pageSize, sort: state.sort,
        ...(state.search ? { search: state.search } : {}),
        ...(state.emotion ? { emotion: state.emotion } : {}),
        ...(onlySaved ? { saved: 'true' } : {}),
      });
      try {
        const data = await api(`/api/history?${q}`);
        $('#history-body').innerHTML = data.items.length ? `
          <div class="table-wrap"><table><thead><tr><th>Date & time</th><th>Emotion</th><th>Original sentence</th><th>Confidence</th><th>Intensity</th><th>Actions</th></tr></thead><tbody>
          ${data.items.map((r) => `<tr>
            <td class="muted tabular" style="white-space:nowrap">${fmtDate(r.created_at)}</td>
            <td>${badge(r.primary_emotion)}</td>
            <td class="td-clip" title="${esc(r.original_text)}">“${esc(r.original_text)}”</td>
            <td class="tabular">${(r.confidence * 100).toFixed(1)}%</td>
            <td>${esc(r.intensity)}</td>
            <td><div class="row" style="gap:.35rem;flex-wrap:nowrap">
              <a class="btn sm alt" href="/result?id=${r.id}">View</a>
              <button class="btn sm alt act-save" data-id="${r.id}" data-saved="${r.saved}" title="Save insight">${r.saved ? '★' : '☆'}</button>
              <button class="btn sm danger act-del" data-id="${r.id}" title="Delete">×</button>
            </div></td>
          </tr>`).join('')}
          </tbody></table></div>` : EMPTY(onlySaved ? 'No saved insights yet' : 'No analyses found', 'Analyses you run will appear here.');

        $('#pagination').innerHTML = `
          <div class="pagination">
            <span>Showing ${data.total ? (data.page - 1) * data.page_size + 1 : 0}–${Math.min(data.page * data.page_size, data.total)} of ${data.total}</span>
            <div class="row">
              <button class="btn sm alt" id="prev-page" ${data.page <= 1 ? 'disabled' : ''}>← Previous</button>
              <span class="tabular">Page ${data.page} / ${data.pages}</span>
              <button class="btn sm alt" id="next-page" ${data.page >= data.pages ? 'disabled' : ''}>Next →</button>
            </div>
          </div>`;
        $('#prev-page')?.addEventListener('click', () => { state.page--; load(); });
        $('#next-page')?.addEventListener('click', () => { state.page++; load(); });

        $$('.act-del').forEach((b) => b.addEventListener('click', async () => {
          if (!confirm('Delete this analysis permanently?')) return;
          try { await api(`/api/history/${b.dataset.id}`, { method: 'DELETE' }); toast('Analysis deleted.', 'success'); load(); }
          catch (e) { toast(e.message, 'error'); }
        }));
        $$('.act-save').forEach((b) => b.addEventListener('click', async () => {
          try {
            await api(`/api/history/${b.dataset.id}/save`, { method: 'PATCH', body: { saved: b.dataset.saved !== 'true' } });
            toast(b.dataset.saved === 'true' ? 'Removed from saved insights.' : 'Saved to insights.', 'success');
            load();
          } catch (e) { toast(e.message, 'error'); }
        }));
      } catch (e) { $('#history-body').innerHTML = `<div class="alert error show"><p>${esc(e.message)}</p></div>`; }
    };

    let t = null;
    $('#h-search').addEventListener('input', (e) => {
      clearTimeout(t);
      t = setTimeout(() => { state.search = e.target.value.trim(); state.page = 1; load(); }, 300);
    });
    $('#h-emotion').addEventListener('change', (e) => { state.emotion = e.target.value; state.page = 1; load(); });
    $('#h-sort').addEventListener('change', (e) => { state.sort = e.target.value; state.page = 1; load(); });
    $('#h-size').addEventListener('change', (e) => { state.pageSize = Number(e.target.value); state.page = 1; load(); });
    $('#delete-all').addEventListener('click', async () => {
      if (!confirm(onlySaved ? 'Delete ALL your saved insights?' : 'Delete ALL your analysis history? This cannot be undone.')) return;
      try {
        const data = await api('/api/history', { method: 'DELETE' });
        toast(`Deleted ${data.deleted_count} records.`, 'success');
        state.page = 1;
        load();
      } catch (e) { toast(e.message, 'error'); }
    });
    const csv = $('#csv-link');
    if (csv) csv.addEventListener('click', async (e) => {
      e.preventDefault();
      try {
        const res = await api('/api/export/csv', { raw: true });
        const blob = await res.blob();
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob); a.download = 'moodsense_history.csv';
        document.body.appendChild(a); a.click(); a.remove();
      } catch (err) { toast(err.message, 'error'); }
    });
    load();
  }

  // ---------- Analytics ----------
  async function analytics() {
    const qs = () => {
      const p = new URLSearchParams();
      if ($('#start').value) p.set('start', $('#start').value);
      if ($('#end').value) p.set('end', $('#end').value);
      return p.toString() ? `?${p}` : '';
    };
    const load = async () => {
      const q = qs();
      $('#analytics-status').textContent = 'Loading real database aggregations…';
      try {
        const [daily, weekly, monthly, distribution, overview] = await Promise.all([
          api(`/api/analytics/daily${q}`), api(`/api/analytics/weekly${q}`),
          api(`/api/analytics/monthly${q}`), api(`/api/analytics/distribution${q}`),
          api('/api/analytics/overview'),
        ]);
        $('#analytics-status').textContent = `${distribution.total} analyses in selected range`;
        const emotions = [...new Set([...(distribution.labels || []), ...Object.keys(EMOJI)])];

        chartEmpty('daily', !daily.points?.some((p) => p.count));
        chart('ch-daily', {
          type: 'bar',
          data: {
            labels: (daily.points || []).map((p) => p.label),
            datasets: emotions.filter((e) => (distribution.counts || {})[e]).map((e) => ({
              label: e, backgroundColor: COLORS[e] || '#2b3cff',
              data: (daily.points || []).map((p) => p.emotions?.[e] || 0), stacked: true,
            })),
          },
          options: { responsive: true, maintainAspectRatio: false, scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } } },
        });

        chartEmpty('weekly', !weekly.points?.some((p) => p.count));
        chart('ch-weekly', {
          type: 'line',
          data: { labels: (weekly.points || []).map((p) => p.label), datasets: [
            { label: 'Analyses', data: (weekly.points || []).map((p) => p.count), borderColor: '#2b3cff', backgroundColor: 'rgba(43,60,255,.12)', fill: true, tension: .3 },
            { label: 'Avg confidence (%)', data: (weekly.points || []).map((p) => p.average_confidence == null ? null : +(p.average_confidence * 100).toFixed(1)), borderColor: '#d99b26', tension: .3, yAxisID: 'y1' },
          ] },
          options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, y1: { position: 'right', min: 0, max: 100, grid: { drawOnChartArea: false } } } },
        });

        chartEmpty('monthly', !monthly.points?.some((p) => p.count));
        chart('ch-monthly', {
          type: 'bar',
          data: { labels: (monthly.points || []).map((p) => p.label), datasets: [
            { label: 'Total analyses', data: (monthly.points || []).map((p) => p.count), backgroundColor: '#2b3cff' },
          ] },
          options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        const cat = overview.emotion_category_distribution || {};
        chartEmpty('category', !Object.values(cat).some(Boolean));
        chart('ch-category', {
          type: 'doughnut',
          data: { labels: Object.keys(cat), datasets: [{ data: Object.values(cat), backgroundColor: ['#2b3cff', '#d24a3c', '#9e9c94', '#d99b26'], borderWidth: 0 }] },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } },
        });

        chartEmpty('total', !daily.points?.some((p) => p.count));
        chart('ch-total', {
          type: 'bar',
          data: { labels: (daily.points || []).map((p) => p.label), datasets: [
            { label: 'Daily total', data: (daily.points || []).map((p) => p.count), backgroundColor: '#161616' },
          ] },
          options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        const conf = overview.confidence_distribution || {};
        chartEmpty('confidence', !Object.values(conf).some(Boolean));
        chart('ch-confidence', {
          type: 'bar',
          data: { labels: Object.keys(conf), datasets: [
            { label: 'Analyses', data: Object.values(conf), backgroundColor: '#2b3cff' },
          ] },
          options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });
      } catch (e) { toast(e.message, 'error'); $('#analytics-status').textContent = e.message; }
    };
    $('#range-form').addEventListener('submit', (e) => { e.preventDefault(); load(); });
    $('#range-reset').addEventListener('click', () => { $('#start').value = ''; $('#end').value = ''; load(); });
    load();
  }

  // ---------- Profile ----------
  async function profile() {
    M.bindStrength('new_password', 'strength-bar', 'strength-label');
    try {
      const me = await api('/api/profile');
      $('#full_name').value = me.full_name;
      $('#username').value = me.username;
      $('#email').value = me.email;
    } catch (e) { toast(e.message, 'error'); }

    $('#profile-form').addEventListener('submit', async (e) => {
      e.preventDefault(); M.clearAlert('profile-alert');
      try {
        await api('/api/profile', { method: 'PUT', body: { full_name: $('#full_name').value.trim(), email: $('#email').value.trim() } });
        M.alertBox('profile-alert', 'Profile updated.', 'success');
        toast('Profile updated.', 'success');
      } catch (err) { M.alertBox('profile-alert', err.message, 'error'); }
    });
    $('#pw-form').addEventListener('submit', async (e) => {
      e.preventDefault(); M.clearAlert('pw-alert');
      const np = $('#new_password').value;
      if (np !== $('#confirm_new_password').value) { M.alertBox('pw-alert', 'New passwords do not match.', 'error'); return; }
      try {
        await api('/api/profile', { method: 'PUT', body: {
          current_password: $('#current_password').value,
          new_password: np,
        } });
        M.alertBox('pw-alert', 'Password changed. Other sessions have been signed out.', 'success');
        $('#pw-form').reset();
      } catch (err) { M.alertBox('pw-alert', err.message, 'error'); }
    });
    $('#delete-account').addEventListener('click', async () => {
      if (!confirm('Permanently delete your account and ALL analyses? This cannot be undone.')) return;
      try {
        await api('/api/profile', { method: 'DELETE' });
        M.clearToken();
        location.href = '/';
      } catch (e) { toast(e.message, 'error'); }
    });
  }

  // ---------- Settings ----------
  async function settings() {
    try {
      const s = await api('/api/settings');
      $('#theme').value = s.theme;
      $('#language').value = s.language;
      $('#sidebar-collapse').value = localStorage.getItem('moodsense_collapsed') === '1' ? '1' : '0';
      $('#n-insights').checked = !!s.notification_preferences?.insights;
      $('#n-product').checked = !!s.notification_preferences?.product;
    } catch (e) { toast(e.message, 'error'); }
    $('#settings-form').addEventListener('submit', async (e) => {
      e.preventDefault(); M.clearAlert('settings-alert');
      try {
        await api('/api/settings', { method: 'PUT', body: { theme: $('#theme').value, language: $('#language').value } });
        M.applyTheme($('#theme').value);
        const sh = $('#shell');
        sh.classList.toggle('collapsed', $('#sidebar-collapse').value === '1');
        localStorage.setItem('moodsense_collapsed', $('#sidebar-collapse').value);
        M.alertBox('settings-alert', 'Settings saved.', 'success');
      } catch (err) { M.alertBox('settings-alert', err.message, 'error'); }
    });
    $('#save-notif').addEventListener('click', async () => {
      try {
        await api('/api/settings', { method: 'PUT', body: { notification_preferences: { insights: $('#n-insights').checked, product: $('#n-product').checked } } });
        toast('Notification preferences saved.', 'success');
      } catch (e) { toast(e.message, 'error'); }
    });
    try {
      const info = await api('/api/model/info');
      $('#model-info').innerHTML = `
        <div class="caption">Active engine</div>
        <h3 style="margin:.4rem 0">${esc(info.backend)}</h3>
        <p style="font-size:.85rem">${esc(info.model_name)}</p>
        <div class="divider"></div>
        <div class="caption">Labels</div>
        <div class="row mt-1">${(info.labels || []).map((l) => `<span class="keyword">${EMOJI[l] || ''} ${esc(l)}</span>`).join('')}</div>
        <p class="note">All predictions come from this loaded model. No results are hardcoded.</p>`;
    } catch { $('#model-info').innerHTML = '<p class="muted">Model information unavailable.</p>'; }
  }

  // ---------- Result detail ----------
  async function loadResult() {
    const id = new URLSearchParams(location.search).get('id');
    if (!id) {
      $('#result-root').innerHTML = EMPTY('No analysis selected', 'Open a record from your history.');
      return;
    }
    try {
      const r = await api(`/api/history/${id}`);
      setMoodBackdrop(r.primary_emotion);
      $('#result-root').innerHTML = `
        <div class="row" style="justify-content:space-between"><div><div class="caption">Analysis #${r.id}</div>
        <h2 style="font-size:clamp(2rem,4vw,3.2rem);margin:6px 0 0">Your result</h2></div>
        <a class="btn sm alt" href="/history">← Back to history</a></div>
        <div class="mt-2">${renderResultCard(r, { showActions: true, showFeedback: true })}</div>`;
      bindResultActions(r);
    } catch (e) {
      $('#result-root').innerHTML = `<div class="alert error show"><p>${esc(e.message)}</p></div>`;
    }
  }

  const CONTROLLERS = {
    dashboard, analyzer, history: () => history(false), saved: () => history(true),
    analytics, profile, settings,
  };
})();
