"use strict";

/* Profile page: view/update details and change password. */

(async function initProfile() {
  const user = await moodsense.requireAuth();
  if (!user) return;
  moodsense.applyTheme(user.theme);

  const content = moodsense.renderShell("/profile");
  content.innerHTML = `
    <div class="page-head"><h2>Profile</h2><p>Your account details and security settings.</p></div>
    <div class="grid two">
      <div class="card">
        <h3>Account information</h3>
        <p class="note">Member since ${moodsense.fmtDateTime(user.created_at)} · user ID ${user.id}</p>
        <label for="full_name">Full name</label>
        <input id="full_name" maxlength="120">
        <label for="email">Email</label>
        <input id="email" type="email">
        <label for="theme">Theme preference</label>
        <select id="theme"><option value="dark">Dark</option><option value="light">Light</option></select>
        <p id="msg" class="success-box" role="status"></p>
        <p id="err" class="error-box" role="alert"></p>
        <button class="btn primary" id="save">Save changes</button>
      </div>
      <div class="card">
        <h3>Change password</h3>
        <label for="current_password">Current password</label>
        <input id="current_password" type="password" autocomplete="current-password">
        <label for="new_password">New password</label>
        <input id="new_password" type="password" autocomplete="new-password">
        <p class="note">At least 8 characters, one letter and one digit.</p>
        <p id="pmsg" class="success-box" role="status"></p>
        <p id="perr" class="error-box" role="alert"></p>
        <button class="btn ghost" id="save-password" style="width:100%">Update password</button>
      </div>
    </div>`;

  const nameInput = document.getElementById("full_name");
  const emailInput = document.getElementById("email");
  const themeSelect = document.getElementById("theme");
  nameInput.value = user.full_name;
  emailInput.value = user.email;
  themeSelect.value = user.theme;

  document.getElementById("save").addEventListener("click", async () => {
    const msg = document.getElementById("msg");
    const err = document.getElementById("err");
    msg.classList.remove("show"); err.classList.remove("show");
    try {
      const updated = await moodsense.api("/api/profile", {
        method: "PUT",
        body: JSON.stringify({ full_name: nameInput.value, email: emailInput.value, theme: themeSelect.value })
      });
      msg.textContent = "Profile updated.";
      msg.classList.add("show");
      localStorage.setItem("moodsense_user", JSON.stringify(updated));
      moodsense.applyTheme(updated.theme);
    } catch (e) { err.textContent = e.message; err.classList.add("show"); }
  });

  document.getElementById("save-password").addEventListener("click", async () => {
    const msg = document.getElementById("pmsg");
    const err = document.getElementById("perr");
    msg.classList.remove("show"); err.classList.remove("show");
    try {
      await moodsense.api("/api/profile", {
        method: "PUT",
        body: JSON.stringify({
          current_password: document.getElementById("current_password").value,
          new_password: document.getElementById("new_password").value
        })
      });
      msg.textContent = "Password changed.";
      msg.classList.add("show");
      document.getElementById("current_password").value = "";
      document.getElementById("new_password").value = "";
    } catch (e) { err.textContent = e.message; err.classList.add("show"); }
  });
})().catch((err) => alert("Could not load profile: " + err.message));
