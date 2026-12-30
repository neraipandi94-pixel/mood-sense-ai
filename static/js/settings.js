"use strict";

/* Settings page: theme, account info, logout, account deletion with confirmation. */

(async function initSettings() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/settings");
  content.innerHTML = `
    <div class="page-head"><h2>Settings</h2><p>Preferences and account controls.</p></div>
    <div class="grid two">
      <div class="card">
        <h3>Appearance</h3>
        <label for="theme">Theme</label>
        <select id="theme"><option value="dark">Dark</option><option value="light">Light</option></select>
        <p class="note">The preference is stored in your database profile and applied on every page.</p>
      </div>
      <div class="card">
        <h3>Account</h3>
        <p><strong>${user.full_name}</strong><br>${user.email}<br>
        <span class="note">Created ${moodsense.fmtDateTime(user.created_at)}</span></p>
        <button class="btn ghost" id="logout-btn" style="width:100%">Log out</button>
      </div>
    </div>
    <div class="card" style="margin-top:1rem;border-color:rgba(239,77,106,.4)">
      <h3>Danger zone</h3>
      <p class="note">Deleting your account permanently removes your profile and all your analysis history.</p>
      <label for="confirm-text">Type DELETE to confirm</label>
      <input id="confirm-text" placeholder="DELETE">
      <button class="btn danger" id="delete-account" style="width:100%;margin-top:1rem">Delete my account</button>
    </div>`;

  const themeSelect = document.getElementById("theme");
  themeSelect.value = user.theme;
  themeSelect.addEventListener("change", async () => {
    await moodsense.api("/api/profile", { method: "PUT", body: JSON.stringify({ theme: themeSelect.value }) });
    moodsense.applyTheme(themeSelect.value);
    const stored = JSON.parse(localStorage.getItem("moodsense_user") || "{}");
    stored.theme = themeSelect.value;
    localStorage.setItem("moodsense_user", JSON.stringify(stored));
  });

  document.getElementById("logout-btn").addEventListener("click", () => moodsense.logout());

  document.getElementById("delete-account").addEventListener("click", async () => {
    const typed = document.getElementById("confirm-text").value.trim();
    if (typed !== "DELETE") { alert('Type DELETE exactly to enable account deletion.'); return; }
    if (!confirm("This permanently deletes your account and history. Continue?")) return;
    await moodsense.api("/api/profile", { method: "DELETE" });
    localStorage.removeItem("moodsense_token");
    localStorage.removeItem("moodsense_user");
    location.replace("/login");
  });
})().catch((err) => alert("Could not load settings: " + err.message));
