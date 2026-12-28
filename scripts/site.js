(() => {
  'use strict';
  const header = document.querySelector('header');
  const menu = document.querySelector('#menu');
  const nav = document.querySelector('#navigation');
  const links = [...nav.querySelectorAll('a')];
  const sections = links.map(link => document.querySelector(link.hash));
  const isMobile = matchMedia('(max-width: 48rem)');

  function setOpen(open) {
    header.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  }

  menu.addEventListener('click', event => {
    const next = !header.classList.contains('open');
    setOpen(next);
    if (next && event.detail === 0) links[0].focus();
  });
  isMobile.addEventListener('change', () => setOpen(false));
  document.addEventListener('click', e => {
    if (header.classList.contains('open') && !menu.contains(e.target)) setOpen(false);
  });
  document.addEventListener('focusin', e => {
    if (!header.contains(e.target)) setOpen(false);
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && header.classList.contains('open')) {
      setOpen(false);
      menu.focus();
    }
  });

  let current = 0;
  function currentSection() {
    const threshold = header.offsetHeight + 0.16 * innerHeight;
    const atEnd = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 3;
    const index = atEnd ? sections.length - 1 : sections.reduce((i, section, n) =>
      section.getBoundingClientRect().top <= threshold ? n : i, 0);
    if (index !== current) {
      links[current].removeAttribute('aria-current');
      links[index].setAttribute('aria-current', 'location');
      current = index;
    }
  }
  addEventListener('scroll', currentSection, {passive: true});
  addEventListener('resize', currentSection);
  addEventListener('pageshow', currentSection);
  document.querySelector('#coursework').addEventListener('toggle', currentSection);
  currentSection();

  const copy = document.querySelector('.copy');
  const status = document.querySelector('.copy-status');
  const email = document.querySelector('.email-group a').textContent;
  copy.hidden = !navigator.clipboard?.writeText;
  let clearStatus;
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(email);
      status.textContent = 'Email copied';
      copy.querySelector('use').setAttribute('href', '#check');
    } catch {
      const selection = getSelection();
      const range = document.createRange();
      range.selectNodeContents(document.querySelector('.email-group a'));
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = 'Email selected for copying';
    }
    clearTimeout(clearStatus);
    clearStatus = setTimeout(() => {
      status.textContent = '';
      copy.querySelector('use').setAttribute('href', '#copy');
    }, 2400);
  });
})();
