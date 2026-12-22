(function () {
  var root = document.documentElement;
  try {
    var saved = localStorage.getItem('ar-theme');
    if (saved) root.setAttribute('data-theme', saved);
  } catch (e) {}

  function syncThemeLabels() {
    var dark = (root.getAttribute('data-theme') || '') === 'dark';
    var btns = document.querySelectorAll('[data-ar-theme-toggle]');
    for (var i = 0; i < btns.length; i++) btns[i].textContent = dark ? '淺色模式' : '深色模式';
  }
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-ar-theme-toggle]') : null;
    if (!t) return;
    var dark = (root.getAttribute('data-theme') || '') === 'dark';
    var next = dark ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('ar-theme', next); } catch (err) {}
    syncThemeLabels();
  });
  syncThemeLabels();

  var SUB_KEY = 'ar-subscriber';
  function isSubscribed() {
    try {
      var raw = localStorage.getItem(SUB_KEY);
      if (!raw) return false;
      var v = JSON.parse(raw);
      return !!(v && v.email);
    } catch (e) { return false; }
  }
  function applySubState() {
    root.setAttribute('data-ar-subscribed', isSubscribed() ? '1' : '0');
  }
  applySubState();

  document.addEventListener('submit', function (e) {
    var form = e.target && e.target.closest ? e.target.closest('[data-ar-subscribe-form]') : null;
    if (!form) return;
    e.preventDefault();
    var input = form.querySelector('input[type="email"]');
    var email = (input && input.value || '').trim();
    var holder = form.parentNode;
    var msg = holder ? holder.querySelector('[data-ar-form-msg]') : null;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      if (msg) { msg.textContent = '請輸入正確的 Email 格式。'; msg.classList.add('is-error'); msg.style.display = ''; }
      if (input) input.focus();
      return;
    }
    try { localStorage.setItem(SUB_KEY, JSON.stringify({ email: email, at: Date.now() })); } catch (err) {}
    applySubState();
    var mailto = 'mailto:ai5888@muse.ai?subject=' + encodeURIComponent('訂閱 AI 實戰情報站每日精選') +
      '&body=' + encodeURIComponent('請把我的 Email 加入 AI 實戰情報站每日精選電子報名單：\n' + email + '\n\n（由 AI 實戰情報站網頁帶入）');
    try { window.location.href = mailto; } catch (err) {}
    if (msg) { msg.textContent = '訂閱完成！全文已解鎖。已幫你開好寄給 ai5888@muse.ai 的訂閱信，按送出即可。'; msg.classList.remove('is-error'); msg.style.display = ''; }
    var toast = document.querySelector('[data-ar-toast]');
    if (!toast) {
      toast = document.createElement('div');
      toast.className = 'ai-radar-toast';
      toast.setAttribute('data-ar-toast', '');
      document.body.appendChild(toast);
    }
    toast.textContent = '已解鎖全文！已幫你打開寄給 ai5888@muse.ai 的訂閱信，按「送出」就完成訂閱。';
    toast.classList.add('is-show');
    setTimeout(function () { toast.classList.remove('is-show'); }, 10000);
  });

  document.addEventListener('click', function (e) {
    var btn = e.target && e.target.closest ? e.target.closest('[data-ar-copy]') : null;
    if (!btn) return;
    var el = document.getElementById(btn.getAttribute('data-ar-copy') || '');
    if (!el) return;
    var text = el.textContent || '';
    var label = btn.textContent;
    function done() {
      btn.textContent = '已複製 ✓';
      setTimeout(function () { btn.textContent = label; }, 1600);
    }
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (err) {}
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
  });

  var CATS = {"money": {"label": "省錢與補助", "en": "MONEY"}, "life": {"label": "生活家務", "en": "LIFE"}, "shopping": {"label": "購物與代辦", "en": "SHOPPING"}, "travel": {"label": "旅遊與訂位", "en": "TRAVEL"}, "operations": {"label": "工作與營運", "en": "OPERATIONS"}, "growth": {"label": "業務、行銷與客服", "en": "GROWTH"}, "research": {"label": "研究與知識", "en": "RESEARCH"}, "creative": {"label": "內容與創作", "en": "CREATIVE"}, "software": {"label": "軟體與開發", "en": "SOFTWARE"}, "games": {"label": "遊戲與模擬", "en": "GAMES"}, "science": {"label": "安全、科學與硬體", "en": "SCIENCE"}, "other": {"label": "其他", "en": "OTHER"}};
  var AGENTS = {"grok-bot": "Grok Bot", "claude-code": "Claude Code", "claude": "Claude", "openclaw": "OpenClaw", "codex": "Codex", "chatgpt": "ChatGPT", "chatgpt-agent": "ChatGPT Agent", "claude-cowork": "Claude Cowork", "meta-muse": "Meta Muse", "gemini": "Gemini", "cursor": "Cursor", "hermes-agent": "Hermes Agent", "manus": "Manus", "replit-agent": "Replit Agent", "perplexity-comet": "Perplexity Comet", "dots": "Dots", "claude-in-chrome": "Claude in Chrome", "devin": "Devin", "github-copilot": "GitHub Copilot", "operator": "Operator", "make": "Make", "lindy": "Lindy", "zapier-agents": "Zapier Agents", "claude-computer-use": "Claude computer use", "alexa-plus": "Alexa+", "microsoft-scout": "Microsoft Scout", "other": "其他自訂 Agent"};
  var dataEl = document.getElementById('articles-data');
  if (!dataEl || !document.getElementById('arGrid')) return;
  var articles = [];
  try { articles = JSON.parse(dataEl.textContent || '[]'); } catch (e) { articles = []; }
  var state = { q: '', sort: 'new' };
  var grid = document.getElementById('arGrid');
  var resultLine = document.getElementById('arResult');
  var input = document.getElementById('arSearch');
  var clearBtn = document.getElementById('arSearchClear');
  var tabs = document.querySelectorAll('[data-ar-sort]');
  var emptyEl = document.getElementById('arEmpty');

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmtDate(d) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || '');
    return m ? (parseInt(m[2], 10) + ' 月 ' + parseInt(m[3], 10) + ' 日') : (d || '');
  }
  function clip(s, n) {
    s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    return s.length > n ? s.slice(0, n) + '…' : s;
  }
  function isFeat(a) { return a.featured === true || String(a.featured == null ? '' : a.featured) === '1'; }
  function card(a) {
    var cat = CATS[a.category] || CATS.other;
    var ag = AGENTS[a.agent] || a.agent || '其他自訂 Agent';
    var extra = '';
    if (a.what) extra += '<p class="ai-radar-card-what"><span class="ai-radar-card-prompt-label">做了什麼</span>' + esc(clip(a.what, 58)) + '</p>';
    if (a.prompt) extra += '<p class="ai-radar-card-prompt"><span class="ai-radar-card-prompt-label">關鍵 Prompt</span>' + esc(clip(a.prompt, 46)) + '</p>';
    return '<a class="ai-radar-card" href="article/' + encodeURIComponent(a.slug) + '.html">' +
      '<div class="ai-radar-cover" style="background:linear-gradient(135deg, var(--ar-cat-' + (CATS[a.category] ? a.category : 'other') + '), var(--ar-cat-' + (CATS[a.category] ? a.category : 'other') + '-2))">' +
      '<span class="ai-radar-cover-mark" aria-hidden="true">' + esc(cat.en.slice(0, 1)) + '</span>' +
      '<div class="ai-radar-cover-top"><span class="ai-radar-cover-cat">' + esc(cat.en) + '</span><span class="ai-radar-cover-agent">' + esc(ag) + '</span></div>' +
      '<div class="ai-radar-cover-title">' + esc(a.title) + '</div></div>' +
      '<div class="ai-radar-card-body"><p class="ai-radar-card-summary">' + esc(a.summary) + '</p>' + extra +
      '<div class="ai-radar-card-meta"><span>' + esc(ag) + '</span><span class="ai-radar-dot">·</span><span>' + esc(fmtDate(a.date)) + '</span>' +
      (isFeat(a) ? '<span class="ai-radar-pill">精選</span>' : '') + '</div></div></a>';
  }
  function render() {
    var q = state.q.trim().toLowerCase();
    var list = articles.filter(function (a) {
      if (!q) return true;
      var hay = [a.title, a.summary, a.what, a.prompt, a.category, a.agent, (CATS[a.category] || {}).label || '', AGENTS[a.agent] || ''].join(' ').toLowerCase();
      return hay.indexOf(q) !== -1;
    });
    if (state.sort === 'top') {
      list = list.slice().sort(function (x, y) {
        if (isFeat(y) !== isFeat(x)) return (isFeat(y) ? 1 : 0) - (isFeat(x) ? 1 : 0);
        return (y.date || '').localeCompare(x.date || '');
      });
    } else {
      list = list.slice().sort(function (x, y) { return (y.date || '').localeCompare(x.date || ''); });
    }
    grid.innerHTML = list.map(card).join('');
    if (resultLine) resultLine.textContent = q ? ('「' + state.q.trim() + '」找到 ' + list.length + ' 則') : ('共 ' + list.length + ' 則案例');
    if (emptyEl) emptyEl.style.display = list.length ? 'none' : 'block';
    grid.style.display = list.length ? '' : 'none';
  }
  if (input) {
    input.addEventListener('input', function () {
      state.q = input.value;
      if (clearBtn) clearBtn.style.display = state.q ? '' : 'none';
      render();
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      state.q = '';
      if (input) input.value = '';
      clearBtn.style.display = 'none';
      render();
    });
  }
  for (var i = 0; i < tabs.length; i++) {
    tabs[i].addEventListener('click', function () {
      state.sort = this.getAttribute('data-ar-sort') || 'new';
      for (var j = 0; j < tabs.length; j++) {
        tabs[j].classList.toggle('is-active', tabs[j] === this);
        tabs[j].setAttribute('aria-selected', tabs[j] === this ? 'true' : 'false');
      }
      render();
    });
  }
  render();
})();
