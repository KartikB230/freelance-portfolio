(() => {
  // Persisted Dark/Light theme toggle
  const root = document.documentElement;
  const themeBtn = document.getElementById('theme-toggle');
  const saved = localStorage.getItem('kb-freelance-theme');
  if (saved === 'light' || saved === 'dark') {
    root.setAttribute('data-theme', saved);
  }
  const syncThemeIcon = () => {
    const isLight = root.getAttribute('data-theme') === 'light';
    if (themeBtn) {
      themeBtn.textContent = isLight ? '☾' : '☀';
      themeBtn.setAttribute('aria-label', isLight ? 'Switch to dark theme' : 'Switch to light theme');
    }
  };
  syncThemeIcon();
  themeBtn?.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    root.setAttribute('data-theme', next);
    localStorage.setItem('kb-freelance-theme', next);
    syncThemeIcon();
  });

  // Mobile menu
  const menuBtn = document.getElementById('menu-toggle');
  const navLinks = document.getElementById('nav-links');
  menuBtn?.addEventListener('click', () => {
    const open = navLinks.classList.toggle('is-open');
    menuBtn.setAttribute('aria-expanded', String(open));
  });
  navLinks?.querySelectorAll('a').forEach((a) => {
    a.addEventListener('click', () => {
      navLinks.classList.remove('is-open');
      menuBtn?.setAttribute('aria-expanded', 'false');
    });
  });

  // Live demo category filter pills
  const filterBtns = document.querySelectorAll('.filter-btn');
  const demoCards = document.querySelectorAll('.demo-card');
  filterBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const filter = btn.getAttribute('data-filter');
      filterBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', String(active));
      });
      demoCards.forEach((card) => {
        const match = filter === 'all' || card.getAttribute('data-category') === filter;
        card.hidden = !match;
      });
    });
  });

  // Service card -> pre-select service in Quote Builder
  const serviceSelect = document.getElementById('q-service');
  document.querySelectorAll('[data-select-service]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-select-service');
      if (serviceSelect && target) {
        const opt = Array.from(serviceSelect.options).find((o) => o.text === target);
        if (opt) serviceSelect.value = opt.value;
      }
      document.getElementById('contact')?.scrollIntoView({ behavior: 'smooth' });
      setTimeout(() => document.getElementById('q-details')?.focus({ preventScroll: true }), 450);
    });
  });

  // Quote Builder form -> structured brief + mailto + clipboard copy
  const quoteForm = document.getElementById('quote-form');
  const quoteErr = document.getElementById('quote-error');
  const briefBox = document.getElementById('brief-output');
  const briefText = document.getElementById('brief-text');
  const mailtoLink = document.getElementById('mailto-link');
  const copyBtn = document.getElementById('copy-brief');
  const copyStatus = document.getElementById('copy-status');

  let currentBrief = '';

  quoteForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    const name = document.getElementById('q-name').value.trim();
    const email = document.getElementById('q-email').value.trim();
    const service = serviceSelect.value;
    const budget = document.getElementById('q-budget').value;
    const details = document.getElementById('q-details').value.trim();

    if (name.length < 2 || !email.includes('@') || details.length < 10) {
      quoteErr.textContent = 'Please fill in your name, a valid email address, and at least a short description of your task.';
      quoteErr.hidden = false;
      briefBox.hidden = true;
      return;
    }

    quoteErr.hidden = true;
    currentBrief = [
      `Hi Kartik,`,
      ``,
      `I would like a quote for: ${service}`,
      `Estimated Budget: ${budget}`,
      `From: ${name} (${email})`,
      ``,
      `Project Details:`,
      details,
    ].join('\n');

    briefText.textContent = currentBrief;
    const subject = encodeURIComponent(`Freelance Inquiry: ${service} (${name})`);
    const body = encodeURIComponent(currentBrief);
    mailtoLink.href = `mailto:kbasrani111@gmail.com?subject=${subject}&body=${body}`;
    briefBox.hidden = false;
    copyStatus.textContent = '';
  });

  copyBtn?.addEventListener('click', async () => {
    if (!currentBrief) return;
    try {
      await navigator.clipboard.writeText(currentBrief);
      copyStatus.textContent = 'Copied to clipboard!';
    } catch {
      copyStatus.textContent = 'Select & press Ctrl+C above.';
    }
  });
})();
