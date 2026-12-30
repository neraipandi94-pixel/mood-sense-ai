/* MoodSense AI — authentication pages */
(() => {
  const { $, api, setToken, esc, alertBox, clearAlert, bindStrength, toast, initTheme } = window.MS;
  const page = document.body.dataset.page;
  const app = $('#app');
  initTheme();

  const logo = `<div class="auth-logo"><a class="brand" href="/"><span class="mark">M</span><span>MoodSense AI</span></a></div>`;
  const next = new URLSearchParams(location.search).get('next') || '/dashboard';

  const VIEWS = {
    login: `
      <div class="auth-wrap"><div class="card auth-card">
        ${logo}
        <h1>Welcome back.</h1>
        <p class="auth-sub">Sign in to your emotion analysis workspace.</p>
        <form id="login-form" novalidate>
          <label for="identifier">Email or username</label>
          <input id="identifier" name="identifier" autocomplete="username" required placeholder="you@example.com">
          <label for="password">Password</label>
          <input id="password" name="password" type="password" autocomplete="current-password" required placeholder="••••••••">
          <label class="check-row"><input type="checkbox" id="remember" name="remember"> Keep me signed in for 7 days</label>
          <div class="field-error" id="err-identifier"></div>
          <div class="alert" id="form-alert"></div>
          <button class="btn block" type="submit" id="submit-btn">Log in <span class="spinner" id="spin"></span></button>
        </form>
        <div class="auth-switch">Forgot your password? <a href="/forgot-password">Reset it</a></div>
        <div class="auth-switch">New here? <a href="/signup">Create an account</a></div>
        <div class="card mt-2" style="padding:.85rem 1rem;background:var(--bg)">
          <div class="caption">Test account (demo only)</div>
          <p style="margin:.35rem 0 0;font-size:.83rem">Email <strong>demo@moodsense.ai</strong> · Password <strong>DemoPass123</strong></p>
        </div>
      </div></div>`,

    signup: `
      <div class="auth-wrap"><div class="card auth-card">
        ${logo}
        <h1>Create your account.</h1>
        <p class="auth-sub">Private, persistent emotion analysis — just for you.</p>
        <form id="signup-form" novalidate>
          <label for="full_name">Full name</label>
          <input id="full_name" required autocomplete="name" placeholder="Alex Morgan">
          <div class="field-error" id="err-full_name"></div>
          <label for="email">Email</label>
          <input id="email" type="email" required autocomplete="email" placeholder="alex@example.com">
          <div class="field-error" id="err-email"></div>
          <label for="username">Username</label>
          <input id="username" required autocomplete="username" placeholder="alex_morgan">
          <div class="field-error" id="err-username"></div>
          <label for="password">Password</label>
          <input id="password" type="password" required autocomplete="new-password" placeholder="At least 8 characters, letter + digit">
          <div class="strength"><div class="strength-bar" id="strength-bar"><span></span><span></span><span></span><span></span></div><div class="strength-label" id="strength-label"></div></div>
          <div class="field-error" id="err-password"></div>
          <label for="confirm_password">Confirm password</label>
          <input id="confirm_password" type="password" required autocomplete="new-password" placeholder="Repeat your password">
          <div class="field-error" id="err-confirm_password"></div>
          <div class="alert" id="form-alert"></div>
          <button class="btn block" type="submit" id="submit-btn">Create account <span class="spinner" id="spin"></span></button>
        </form>
        <div class="auth-switch">Already have an account? <a href="/login">Log in</a></div>
      </div></div>`,

    'forgot-password': `
      <div class="auth-wrap"><div class="card auth-card">
        ${logo}
        <h1>Reset your password.</h1>
        <p class="auth-sub">Enter your account email and we'll issue a time-limited reset link.</p>
        <form id="forgot-form" novalidate>
          <label for="email">Email</label>
          <input id="email" type="email" required autocomplete="email" placeholder="you@example.com">
          <div class="alert" id="form-alert"></div>
          <button class="btn block" type="submit" id="submit-btn">Send reset link <span class="spinner" id="spin"></span></button>
        </form>
        <div class="auth-switch"><a href="/login">← Back to login</a></div>
      </div></div>`,

    'reset-password': `
      <div class="auth-wrap"><div class="card auth-card">
        ${logo}
        <h1>Choose a new password.</h1>
        <p class="auth-sub">Paste the reset token you received, then set a strong new password.</p>
        <form id="reset-form" novalidate>
          <label for="token">Reset token</label>
          <input id="token" required placeholder="Paste token here">
          <label for="password">New password</label>
          <input id="password" type="password" required autocomplete="new-password" placeholder="At least 8 characters, letter + digit">
          <div class="strength"><div class="strength-bar" id="strength-bar"><span></span><span></span><span></span><span></span></div><div class="strength-label" id="strength-label"></div></div>
          <label for="confirm_password">Confirm new password</label>
          <input id="confirm_password" type="password" required autocomplete="new-password">
          <div class="alert" id="form-alert"></div>
          <button class="btn block" type="submit" id="submit-btn">Update password <span class="spinner" id="spin"></span></button>
        </form>
        <div class="auth-switch"><a href="/login">← Back to login</a></div>
      </div></div>`,
  };

  if (!VIEWS[page]) return;
  app.innerHTML = VIEWS[page];

  function busy(on) {
    const btn = $('#submit-btn'); const spin = $('#spin');
    if (btn) btn.disabled = on;
    if (spin) spin.classList.toggle('show', on);
  }
  function showFieldErrors(errs) {
    $$('.field-error').forEach((e) => { e.textContent = ''; });
    if (!errs || !Array.isArray(errs)) return;
    errs.forEach((err) => {
      const key = (err.loc || []).slice(-1)[0];
      const el = document.getElementById(`err-${key}`);
      if (el) el.textContent = err.msg || 'Invalid value';
    });
  }

  if (page === 'login') {
    $('#login-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      clearAlert('form-alert');
      busy(true);
      try {
        const data = await api('/api/auth/login', {
          method: 'POST', auth: false,
          body: {
            identifier: $('#identifier').value.trim(),
            password: $('#password').value,
            remember: $('#remember').checked,
          },
        });
        setToken(data.access_token);
        toast(`Welcome back, ${data.user.full_name.split(' ')[0]}.`, 'success');
        location.href = next.startsWith('/') ? next : '/dashboard';
      } catch (err) {
        alertBox('form-alert', err.message, 'error');
        busy(false);
      }
    });
  }

  if (page === 'signup') {
    bindStrength('password', 'strength-bar', 'strength-label');
    $('#signup-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      clearAlert('form-alert');
      busy(true);
      try {
        await api('/api/auth/register', {
          method: 'POST', auth: false,
          body: {
            full_name: $('#full_name').value.trim(),
            email: $('#email').value.trim(),
            username: $('#username').value.trim(),
            password: $('#password').value,
            confirm_password: $('#confirm_password').value,
          },
        });
        alertBox('form-alert', 'Account created. Redirecting to login…', 'success');
        setTimeout(() => location.href = '/login', 900);
      } catch (err) {
        showFieldErrors(err.details?.errors);
        alertBox('form-alert', err.message, 'error');
        busy(false);
      }
    });
  }

  if (page === 'forgot-password') {
    $('#forgot-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      clearAlert('form-alert');
      busy(true);
      try {
        const data = await api('/api/auth/forgot-password', { method: 'POST', auth: false, body: { email: $('#email').value.trim() } });
        const tokenHtml = data.reset_token
          ? `<p style="margin-top:.8rem;font-size:.82rem"><strong>Development mode token:</strong><br><code style="word-break:break-all;font-size:.76rem">${esc(data.reset_token)}</code><br><a href="/reset-password?token=${encodeURIComponent(data.reset_token)}" style="color:var(--hot);font-weight:800">Open reset page →</a></p>`
          : '';
        const el = $('#form-alert');
        el.className = 'alert show success';
        el.innerHTML = `<p>${esc(data.message)}</p>${tokenHtml}`;
      } catch (err) {
        alertBox('form-alert', err.message, 'error');
      } finally { busy(false); }
    });
  }

  if (page === 'reset-password') {
    const tokenParam = new URLSearchParams(location.search).get('token');
    if (tokenParam) $('#token').value = tokenParam;
    bindStrength('password', 'strength-bar', 'strength-label');
    $('#reset-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      clearAlert('form-alert');
      busy(true);
      try {
        await api('/api/auth/reset-password', {
          method: 'POST', auth: false,
          body: {
            token: $('#token').value.trim(),
            password: $('#password').value,
            confirm_password: $('#confirm_password').value,
          },
        });
        alertBox('form-alert', 'Password updated. Redirecting to login…', 'success');
        setTimeout(() => location.href = '/login', 1100);
      } catch (err) {
        alertBox('form-alert', err.message, 'error');
        busy(false);
      }
    });
  }
})();
