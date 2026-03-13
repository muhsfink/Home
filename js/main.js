/* Hilltop Management Group — main.js */

// ─── Nav Scroll ──────────────────────────────────────────────
function initNavScroll() {
  const nav = document.getElementById('site-nav');
  if (!nav) return;
  window.addEventListener('scroll', function() {
    nav.classList.toggle('nav--scrolled', window.scrollY > 80);
  }, { passive: true });
}

// ─── Mobile Nav Toggle ───────────────────────────────────────
function initMobileNav() {
  const toggle = document.querySelector('.nav__toggle');
  const links  = document.querySelector('.nav__links');
  if (!toggle || !links) return;

  toggle.addEventListener('click', function() {
    const isOpen = toggle.getAttribute('aria-expanded') === 'true';
    toggle.setAttribute('aria-expanded', String(!isOpen));
    links.classList.toggle('nav__links--open');
  });

  links.querySelectorAll('.nav__link').forEach(function(link) {
    link.addEventListener('click', function() {
      toggle.setAttribute('aria-expanded', 'false');
      links.classList.remove('nav__links--open');
    });
  });

  // Close on outside click
  document.addEventListener('click', function(e) {
    if (!nav.contains(e.target)) {
      toggle.setAttribute('aria-expanded', 'false');
      links.classList.remove('nav__links--open');
    }
  });
}

// ─── Smooth Scroll ───────────────────────────────────────────
function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
    anchor.addEventListener('click', function(e) {
      var href = anchor.getAttribute('href');
      if (href === '#') return;
      var target = document.querySelector(href);
      if (!target) return;
      e.preventDefault();
      var navHeight = parseInt(getComputedStyle(document.documentElement).getPropertyValue('--nav-height')) || 72;
      var top = target.getBoundingClientRect().top + window.scrollY - navHeight;
      window.scrollTo({ top: top, behavior: 'smooth' });
    });
  });
}

// ─── Scroll Animations ───────────────────────────────────────
function initScrollAnimations() {
  var prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) {
    document.querySelectorAll('.animate-on-scroll').forEach(function(el) {
      el.style.opacity = '1';
      el.style.transform = 'none';
    });
    document.querySelectorAll('.yield-tier__bar').forEach(function(bar) {
      bar.style.width = bar.style.getPropertyValue('--bar-width') || '100%';
    });
    return;
  }

  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15 });

  document.querySelectorAll('.animate-on-scroll').forEach(function(el) {
    observer.observe(el);
  });

  // Yield bar trigger
  var barObserver = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        barObserver.unobserve(entry.target);
      }
    });
  }, { threshold: 0.3 });

  document.querySelectorAll('.yield-tier__bar').forEach(function(bar) {
    barObserver.observe(bar);
  });
}

// ─── Tabs ─────────────────────────────────────────────────────
function initTabs() {
  var tabBtns   = document.querySelectorAll('.tab-btn');
  var tabPanels = document.querySelectorAll('.tab-panel');
  if (!tabBtns.length) return;

  tabBtns.forEach(function(btn) {
    btn.addEventListener('click', function() {
      var target = btn.dataset.tab;

      tabBtns.forEach(function(b) {
        b.classList.remove('tab-btn--active');
        b.setAttribute('aria-selected', 'false');
      });
      tabPanels.forEach(function(p) {
        p.classList.remove('tab-panel--active');
      });

      btn.classList.add('tab-btn--active');
      btn.setAttribute('aria-selected', 'true');

      var panel = document.getElementById(target);
      if (panel) panel.classList.add('tab-panel--active');
    });
  });
}

// ─── Active Nav Highlight ─────────────────────────────────────
function initNavHighlight() {
  var sections = document.querySelectorAll('section[id]');
  var navLinks = document.querySelectorAll('.nav__link');
  if (!sections.length || !navLinks.length) return;

  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        navLinks.forEach(function(l) { l.classList.remove('nav__link--active'); });
        var active = document.querySelector('.nav__link[href="#' + entry.target.id + '"]');
        if (active) active.classList.add('nav__link--active');
      }
    });
  }, { rootMargin: '-40% 0px -55% 0px' });

  sections.forEach(function(s) { observer.observe(s); });
}

// ─── Table Row Hover ──────────────────────────────────────────
function initTableInteractions() {
  document.querySelectorAll('.data-table--dark tbody tr').forEach(function(row) {
    row.addEventListener('mouseenter', function() { row.classList.add('is-hovered'); });
    row.addEventListener('mouseleave', function() { row.classList.remove('is-hovered'); });
  });
}

// ─── Contact Form ─────────────────────────────────────────────
function initContactForm() {
  var form = document.getElementById('contact-form');
  if (!form) return;

  form.addEventListener('submit', function(e) {
    e.preventDefault();
    var name    = form.querySelector('#f-name').value.trim();
    var email   = form.querySelector('#f-email').value.trim();
    var size    = form.querySelector('#f-size').value;
    var message = form.querySelector('#f-message').value.trim();

    var subject = encodeURIComponent('Capital Infrastructure Platform Inquiry — ' + name);
    var body    = encodeURIComponent(
      'Name: ' + name + '\n' +
      'Email: ' + email + '\n' +
      'Vehicle Size: ' + size + '\n\n' +
      'Message:\n' + message
    );

    window.location.href = 'mailto:dan@hilltopmanagementgroup.com?subject=' + subject + '&body=' + body;
  });
}

// ─── Init ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
  initNavScroll();
  initMobileNav();
  initSmoothScroll();
  initScrollAnimations();
  initTabs();
  initNavHighlight();
  initTableInteractions();
  initContactForm();
});
