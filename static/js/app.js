"use strict";

/* Shared helpers: API calls, auth guard, sidebar rendering, logout. */

const TOKEN_KEY = "moodsense_token";
const USER_KEY = "moodsense_user";

const MOODS = {
  Happy: { emoji: "😊", color: "#2ecc71" },
  Excited: { emoji: "🤩", color: "#f97316" },
  Sad: { emoji: "😢", color: "#3b82f6" },
  Angry: { emoji: "😡", color: "#ef4444" },
  Bored: { emoji: "🥱", color: "#8b5cf6" }
};

const moodsense = {
  token() { return localStorage.getItem(TOKEN_KEY); },

  async api(path, options = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    if (this.token()) headers.Authorization = `Bearer ${this.token()}`;
    const res = await fetch(path, { ...options, headers });
    let data = null;
    try { data = await res.json(); } catch (_) { /* non-JSON */ }
    if (!res.ok) throw Object.assign(new Error((data && data.detail) || `Request failed (${res.status})`), { status: res.status });
    return data;
  },

  authHeaders() {
    return { Authorization: `Bearer ${this.token()}` };
  },

  saveSession(access_token, user) {
    localStorage.setItem(TOKEN_KEY, access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  },

  cachedUser() {
    try { return JSON.parse(localStorage.getItem(USER_KEY)); } catch (_) { return null; }
  },

  async requireAuth() {
    try {
      const user = await this.api("/api/auth/me");
      localStorage.setItem(USER_KEY, JSON.stringify(user));
      return user;
    } catch (err) {
      if (err.status === 401) {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
        location.replace("/login");
        return null;
      }
      throw err;
    }
  },

  async logout() {
    try { await this.api("/api/auth/logout", { method: "POST" }); } catch (_) { /* server may be down */ }
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    location.replace("/login");
  },

  applyTheme(theme) {
    document.body.classList.toggle("light", theme === "light");
  },

  renderShell(activePage) {
    const items = [
      ["/dashboard", "📊", "Dashboard"],
      ["/analyzer", "🧠", "AI Analyzer"],
      ["/history", "🕘", "Mood History"],
      ["/analytics", "📈", "Analytics"],
      ["/profile", "👤", "Profile"],
      ["/settings", "⚙️", "Settings"]
    ];
    const mount = document.getElementById("shell");
    mount.className = "shell";
    mount.innerHTML = `
      <aside class="sidebar">
        <a class="brand" href="/dashboard"><span class="mark">🧠</span> MoodSense AI</a>
        ${items.map(([href, icon, label]) => `
          <a class="nav-item ${href === activePage ? "active" : ""}" href="${href}"><span>${icon}</span>${label}</a>`).join("")}
        <div class="spacer"></div>
        <a class="nav-item" href="#" id="logout-link"><span>🚪</span>Logout</a>
        <div class="whoami" id="whoami"></div>
      </aside>
      <div class="content" id="content"></div>`;
    document.getElementById("logout-link").addEventListener("click", (e) => {
      e.preventDefault();
      this.logout();
    });
    return document.getElementById("content");
  },

  pageFrame(title, subtitle) {
    const content = document.getElementById("content");
    content.insertAdjacentHTML("afterbegin", `
      <div class="page-head">
        <h2>${title}</h2>
        <p>${subtitle}</p>
      </div>`);
    return content;
  },

  fmtDateTime(iso) {
    const d = new Date(iso);
    return d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  },

  moodBadge(mood) {
    const color = (MOODS[mood] || { color: "#7c5cff" }).color;
    return `<span class="badge" style="background:${color}">${mood}</span>`;
  }
};
