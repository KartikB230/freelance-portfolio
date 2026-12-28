(() => {
  // Mobile nav toggle
  const navToggle = document.getElementById('nav-toggle');
  const primaryNav = document.getElementById('primary-nav');
  if (navToggle && primaryNav) {
    navToggle.addEventListener('click', () => {
      const open = primaryNav.classList.toggle('is-open');
      navToggle.setAttribute('aria-expanded', String(open));
    });
    primaryNav.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        primaryNav.classList.remove('is-open');
        navToggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // Standard vs Annual Care Plan pricing toggle
  const btnStd = document.getElementById('btn-standard');
  const btnAnn = document.getElementById('btn-annual');
  const setPricingMode = (mode) => {
    const isAnnual = mode === 'annual';
    btnStd.classList.toggle('is-active', !isAnnual);
    btnStd.setAttribute('aria-pressed', String(!isAnnual));
    btnAnn.classList.toggle('is-active', isAnnual);
    btnAnn.setAttribute('aria-pressed', String(isAnnual));

    document.querySelectorAll('[data-price-std]').forEach((el) => {
      el.textContent = isAnnual ? el.dataset.priceAnnual : el.dataset.priceStd;
    });
    document.querySelectorAll('[data-unit-std]').forEach((el) => {
      el.textContent = isAnnual ? el.dataset.unitAnnual : el.dataset.unitStd;
    });
  };
  btnStd?.addEventListener('click', () => setPricingMode('standard'));
  btnAnn?.addEventListener('click', () => setPricingMode('annual'));

  // Native <dialog> booking modal with light dismiss
  const dialog = document.getElementById('booking-dialog');
  const form = document.getElementById('booking-form');
  const fieldsWrap = document.getElementById('booking-fields');
  const successWrap = document.getElementById('booking-success');
  const successSummary = document.getElementById('success-summary');
  const serviceSelect = document.getElementById('bk-service');
  const dateInput = document.getElementById('bk-date');
  const errorEl = document.getElementById('booking-error');

  if (dateInput) {
    const tomorrow = new Date(Date.now() + 86400000).toISOString().split('T')[0];
    dateInput.min = tomorrow;
    dateInput.value = tomorrow;
  }

  const openModal = (serviceLabel) => {
    fieldsWrap.hidden = false;
    successWrap.hidden = true;
    errorEl.hidden = true;
    if (serviceLabel) {
      const match = Array.from(serviceSelect.options).find(
        (opt) => opt.value.toLowerCase() === serviceLabel.toLowerCase() || opt.text.toLowerCase() === serviceLabel.toLowerCase()
      );
      if (match) serviceSelect.value = match.value;
    }
    if (typeof dialog.showModal === 'function') {
      dialog.showModal();
    } else {
      dialog.setAttribute('open', '');
    }
  };

  const closeModal = () => {
    if (typeof dialog.close === 'function') dialog.close();
    else dialog.removeAttribute('open');
  };

  document.querySelectorAll('[data-open-booking]').forEach((btn) => {
    btn.addEventListener('click', () => openModal(btn.getAttribute('data-open-booking')));
  });
  document.getElementById('close-booking')?.addEventListener('click', closeModal);
  document.getElementById('cancel-booking')?.addEventListener('click', closeModal);
  document.getElementById('done-booking')?.addEventListener('click', closeModal);

  // Light dismiss on backdrop click
  dialog?.addEventListener('click', (event) => {
    const rect = dialog.getBoundingClientRect();
    const clickedOutside =
      event.clientX < rect.left ||
      event.clientX > rect.right ||
      event.clientY < rect.top ||
      event.clientY > rect.bottom;
    if (clickedOutside) closeModal();
  });

  form?.addEventListener('submit', (event) => {
    event.preventDefault();
    const name = document.getElementById('bk-name').value.trim();
    const email = document.getElementById('bk-email').value.trim();
    const date = dateInput.value;
    const slot = document.getElementById('bk-slot').value;
    const service = serviceSelect.value;

    if (name.length < 2 || !email.includes('@') || !date) {
      errorEl.textContent = 'Please enter your name, a valid email address, and a preferred date.';
      errorEl.hidden = false;
      return;
    }

    errorEl.hidden = true;
    fieldsWrap.hidden = true;
    successWrap.hidden = false;
    successSummary.textContent = `Thanks, ${name}! We reserved a demo request for "${service}" on ${date} (${slot}). Confirmation preview would be emailed to ${email}.`;
  });
})();
