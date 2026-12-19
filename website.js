(() => {
  'use strict';
  // Keep blank messages and accidental repeat clicks out of the inbox.
  for (const form of document.querySelectorAll('form.beta-form')) {
    const send = form.querySelector('button[type="submit"]');
    const reset = () => { send.disabled = false; send.removeAttribute('aria-busy'); };
    window.addEventListener('pageshow', reset);
    for (const field of form.querySelectorAll('input[type=text][required], textarea[required]')) {
      field.addEventListener('input', () => field.setCustomValidity(
        field.value && !field.value.trim() ? 'Please enter more than spaces.' : ''
      ));
    }
    form.addEventListener('submit', event => {
      if (send.disabled) { event.preventDefault(); return; }
      send.disabled = true;
      send.setAttribute('aria-busy', 'true');
      setTimeout(reset, 10000);
    });
  }
  const menu = document.querySelector('.menu-toggle');
  const nav = document.getElementById('primary-nav');
  if (menu && nav) {
    document.documentElement.classList.add('has-js');
    menu.hidden = false;
    const closeMenu = () => { menu.textContent = 'Menu'; menu.setAttribute('aria-expanded', 'false'); nav.classList.remove('is-open'); };
    menu.addEventListener('click', () => {
      const open = menu.getAttribute('aria-expanded') !== 'true';
      menu.setAttribute('aria-expanded', String(open));
      menu.textContent = open ? 'Close' : 'Menu';
      nav.classList.toggle('is-open', open);
    });
    nav.addEventListener('click', event => {
      const link = event.target.closest('a');
      if (!link || !nav.classList.contains('is-open')) return;
      closeMenu();
      if (link.hash) {
        const target = document.getElementById(link.hash.slice(1));
        if (target) {
          target.tabIndex = -1;
          target.focus({preventScroll: true});
        }
      }
    });
    menu.closest('header').addEventListener('focusout', event => {
      if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget)) closeMenu();
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') { closeMenu(); menu.focus(); }
    });
    document.addEventListener('click', event => { if (!event.target.closest('.nav')) closeMenu(); });
    window.matchMedia('(max-width: 1150px)').addEventListener('change', closeMenu);
  }
})();
