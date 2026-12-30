"use strict";

/* Login and signup page logic. Redirects logged-in users to the dashboard. */

(async function initAuth() {
  const path = location.pathname;
  const isSignup = path === "/signup";

  if (moodsense.token()) {
    try {
      await moodsense.api("/api/auth/me");
      location.replace("/dashboard");
      return;
    } catch (_) { /* stale token: fall through to the form */ }
  }

  document.body.innerHTML = `
  <div class="auth-wrap">
    <form class="auth-card" id="auth-form">
      <div class="auth-logo"><span class="mark">🧠</span> MoodSense AI</div>
      <p class="auth-tag">Understand Your Words. Discover Your Mood.</p>
      <h1>${isSignup ? "Create your account" : "Welcome back"}</h1>

      ${isSignup ? `<label for="full_name">Full name</label>
      <input id="full_name" autocomplete="name" required maxlength="120">` : ""}

      <label for="email">Email</label>
      <input id="email" type="email" autocomplete="email" required>

      <label for="password">Password</label>
      <input id="password" type="password" autocomplete="${isSignup ? "new-password" : "current-password"}" required>

      ${isSignup ? `<label for="confirm_password">Confirm password</label>
      <input id="confirm_password" type="password" autocomplete="new-password" required>
      <p class="note">At least 8 characters, with one letter and one digit.</p>` : ""}

      ${isSignup ? "" : `<div class="check-row">
        <input type="checkbox" id="remember"><label for="remember" style="margin:0">Remember me for 7 days</label>
      </div>`}

      <p id="message" class="error-box" role="alert"></p>
      <p id="success" class="success-box" role="status"></p>

      <button class="btn primary" id="submit" type="submit">${isSignup ? "Sign up" : "Log in"}</button>

      <p class="auth-switch">
        ${isSignup ? `Already have an account? <a href="/login">Log in</a>`
                  : `New here? <a href="/signup">Create an account</a>`}
      </p>
    </form>
  </div>`;

  const form = document.getElementById("auth-form");
  const message = document.getElementById("message");
  const success = document.getElementById("success");
  const submit = document.getElementById("submit");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.classList.remove("show");
    success.classList.remove("show");
    submit.disabled = true;

    const payload = isSignup
      ? {
          full_name: document.getElementById("full_name").value.trim(),
          email: document.getElementById("email").value.trim(),
          password: document.getElementById("password").value,
          confirm_password: document.getElementById("confirm_password").value
        }
      : {
          email: document.getElementById("email").value.trim(),
          password: document.getElementById("password").value,
          remember: document.getElementById("remember").checked
        };

    try {
      if (isSignup) {
        if (!payload.full_name || payload.full_name.length < 2) throw new Error("Enter your full name.");
        if (payload.password !== payload.confirm_password) throw new Error("Passwords do not match.");
        const res = await moodsense.api("/api/auth/register", { method: "POST", body: JSON.stringify(payload) });
        success.textContent = res.message + " Redirecting to login…";
        success.classList.add("show");
        setTimeout(() => (location.href = "/login"), 1200);
      } else {
        const res = await moodsense.api("/api/auth/login", { method: "POST", body: JSON.stringify(payload) });
        moodsense.saveSession(res.access_token, res.user);
        /* Go back to the landing page — the analyzer is there and works when logged in */
        location.href = "/";
      }
    } catch (err) {
      message.textContent = err.message;
      message.classList.add("show");
      submit.disabled = false;
    }
  });
})();
