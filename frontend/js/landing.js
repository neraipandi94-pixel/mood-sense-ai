/* MoodSense AI — landing: real text inference + browser-side face expressions */
(() => {
  const { $, api, setMoodBackdrop, getToken, esc, toast } = window.MS;
  const $id = (id) => document.getElementById(id);

  const marquee = $id('mq');
  if (marquee) marquee.textContent = 'Happy 😄 Sad 😢 Angry 😠 Surprised 😲 Neutral 😐 '.repeat(6);

  // ---------- Sentence analysis (real API only, no fake lexicon) ----------
  let timer = null;
  let lastEmotion = '';
  const input = $id('t');
  const signinNote = $id('signin-note');

  function updateSigninNote() {
    if (!signinNote) return;
    signinNote.style.display = getToken() ? 'none' : 'block';
  }
  updateSigninNote();

  async function runSentence() {
    const text = (input?.value || '').trim();
    if (!text) {
      $id('lab').textContent = 'Neutral';
      $id('emo').textContent = '😐';
      $id('fill').style.width = '0%';
      $id('why').textContent = 'Start typing to see a real model prediction.';
      document.body.classList.remove('pos', 'neg');
      return;
    }
    if (!getToken()) {
      $id('lab').textContent = 'Sign in required';
      $id('emo').textContent = '😐';
      $id('fill').style.width = '0%';
      $id('why').innerHTML = 'Create a free account or log in to analyse with our AI model — no simulated results.';
      return;
    }
    $id('why').textContent = 'Analysing with the AI model…';
    try {
      const r = await api('/api/analyze', { method: 'POST', body: { text } });
      setMoodBackdrop(r.primary_emotion);
      $id('lab').textContent = r.primary_emotion;
      $id('emo').textContent = window.MS.EMOJI[r.primary_emotion] || '😐';
      $id('fill').style.width = `${Math.round(r.confidence * 100)}%`;
      $id('why').innerHTML = `<strong>${(r.confidence * 100).toFixed(1)}% confidence${r.secondary_emotion ? ` · ${esc(r.secondary_emotion)} also detected` : ''}</strong> — ${esc(r.explanation.split('. ')[0])}. <a href="/result?id=${r.id}" style="color:var(--hot);font-weight:800">Open full result →</a>`;
      if (r.primary_emotion !== lastEmotion) {
        lastEmotion = r.primary_emotion;
        $id('emo').classList.add('pop');
        setTimeout(() => $id('emo').classList.remove('pop'), 350);
      }
    } catch (e) {
      $id('why').textContent = e.message;
      toast(e.message, 'error');
    }
  }

  if (input) {
    input.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(runSentence, 900);
    });
  }

  // ---------- Face expression scanning (in-browser, face-api.js) ----------
  const NAMES = ['happy', 'sad', 'angry', 'surprised', 'neutral', 'fearful', 'disgusted'];
  const EMO = { happy: '😄', sad: '😢', angry: '😠', surprised: '😲', neutral: '😐', fearful: '😨', disgusted: '🤢' };
  const TONE = { happy: 'pos', sad: 'neg', angry: 'neg', fearful: 'neg', disgusted: 'neg', surprised: '', neutral: '' };
  const bars = $id('bars');
  if (bars) {
    bars.innerHTML = NAMES.map((n) => `
      <div class="row-bar">${EMO[n]} ${n}<div class="bar"><div id="b-${n}"></div></div></div>`).join('');
  }
  const MODEL_URL = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api@1.7.15/model/';
  let stream = null, ready = false, run = 0;

  async function loop(id) {
    if (id !== run) return;
    try {
      const r = await window.faceapi.detectSingleFace($id('v'), new window.faceapi.TinyFaceDetectorOptions()).withFaceExpressions();
      if (id !== run) return;
      if (r) {
        const e = r.expressions;
        NAMES.forEach((n) => { $id(`b-${n}`).style.width = `${Math.round((e[n] || 0) * 100)}%`; });
        const top = NAMES.reduce((a, b) => (e[a] || 0) > (e[b] || 0) ? a : b);
        $id('mood').textContent = `${EMO[top]} ${top[0].toUpperCase() + top.slice(1)}`;
        document.body.classList.remove('pos', 'neg');
        if (TONE[top]) document.body.classList.add(TONE[top]);
      } else {
        $id('mood').textContent = 'No face found';
      }
    } catch {
      if (id === run) $id('msg').textContent = 'Face detection paused. Try restarting the camera.';
    }
    if (id === run) setTimeout(() => loop(id), 200);
  }

  function stopCamera() {
    run++;
    if (stream) stream.getTracks().forEach((t) => t.stop());
    stream = null;
    $id('fr').classList.remove('on');
    $id('mood').textContent = 'Camera off';
    NAMES.forEach((n) => { $id(`b-${n}`).style.width = 0; });
    document.body.classList.remove('pos', 'neg');
  }

  const stopBtn = $id('stop');
  const startBtn = $id('start');
  if (stopBtn) stopBtn.addEventListener('click', stopCamera);
  if (startBtn) startBtn.addEventListener('click', async () => {
    stopCamera();
    const id = run;
    try {
      $id('msg').textContent = 'Loading the face model…';
      if (!window.faceapi) throw new Error('Face model library could not load. Check your internet connection.');
      if (!ready) {
        await window.faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL);
        await window.faceapi.nets.faceExpressionNet.loadFromUri(MODEL_URL);
        ready = true;
      }
      const s = await navigator.mediaDevices.getUserMedia({ video: true });
      if (id !== run) { s.getTracks().forEach((t) => t.stop()); return; }
      stream = s;
      $id('v').srcObject = s;
      await $id('v').play();
      $id('fr').classList.add('on');
      $id('msg').textContent = 'Your video stays on this device — frames are never uploaded or stored.';
      loop(id);
    } catch (err) {
      $id('msg').textContent = 'Could not start. Allow camera access, check your internet connection, and open the page through localhost.';
      toast(err.message || 'Camera unavailable', 'error');
    }
  });
  window.addEventListener('beforeunload', stopCamera);
})();
