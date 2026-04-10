/* ============================================================================
   BELLUM — Beginner's Guide
   Interactivity layer · vanilla JS, zero dependencies
   ----------------------------------------------------------------------------
   Features:
   1.  Sticky TOC scroll-spy
   2.  Live keybind search ('/' to focus)
   3.  Role roster filter (all / starter / leadership / weapons)
   4.  Health-state interactive flow + 300s grace-state timer
   5.  Treatment checklist tabs (basic / medic)
   6.  Faction tabs
   7.  Reading-progress meter (CH N/13)
   8.  Paper-mode toggle (P)
   9.  Print button
   10. Help panel (?)
   11. Keyboard nav (J/K, ↑/↓, Esc, /, P, ?)
   ========================================================================== */

(() => {
  'use strict';

  // ────────────────────────────────────────────────────────────
  // 0. Helpers
  // ────────────────────────────────────────────────────────────
  const $  = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const on = (el, ev, fn, opts) => el && el.addEventListener(ev, fn, opts);

  // ────────────────────────────────────────────────────────────
  // 1. Scroll-spy TOC + reading progress
  // ────────────────────────────────────────────────────────────
  const chapters = $$('.chapter');
  const tocLinks = $$('.toc-list a');
  const rpCur    = $('#rp-cur');
  const rpBar    = $('.rp-bar');

  const linkByCh = new Map();
  tocLinks.forEach(a => {
    const n = parseInt(a.dataset.jump, 10);
    if (!Number.isNaN(n)) linkByCh.set(n, a);
  });

  const setActiveChapter = (n) => {
    tocLinks.forEach(a => a.classList.toggle('active', parseInt(a.dataset.jump,10) === n));
    if (rpCur) rpCur.textContent = String(n).padStart(2,'0');
    if (rpBar) rpBar.style.transform = `scaleX(${n/13})`;
  };

  // IntersectionObserver: pick the chapter whose top is closest to the
  // top of the viewport but still above ~40% mark.
  const visible = new Map();
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      const n = parseInt(e.target.dataset.chapter, 10);
      if (e.isIntersecting) visible.set(n, e.intersectionRatio);
      else visible.delete(n);
    });
    if (visible.size === 0) return;
    // Pick the lowest-numbered visible chapter (the one we just scrolled into)
    const next = Math.min(...visible.keys());
    setActiveChapter(next);
  }, {
    rootMargin: '-20% 0px -55% 0px',
    threshold: [0, 0.25, 0.5, 0.75, 1],
  });
  chapters.forEach(c => io.observe(c));

  // Smooth-scroll TOC clicks (CSS scroll-behavior covers most of it but
  // we focus the heading for a11y too)
  tocLinks.forEach(a => {
    on(a, 'click', (e) => {
      const href = a.getAttribute('href');
      if (!href || !href.startsWith('#')) return;
      const target = document.querySelector(href);
      if (!target) return;
      // Let the browser do the scroll, but update active state immediately
      const n = parseInt(a.dataset.jump, 10);
      if (!Number.isNaN(n)) setActiveChapter(n);
    });
  });

  // ────────────────────────────────────────────────────────────
  // 2. Keybind search
  // ────────────────────────────────────────────────────────────
  const kbSearch = $('#kb-search');
  const kbEmpty  = $('.kb-empty');
  const kbRows   = $$('.kb-row');
  const kbGroups = $$('.kb-group-row');

  const filterKeybinds = (q) => {
    const query = q.trim().toLowerCase();
    let anyVisible = false;
    const groupHasVisible = new Map();
    kbRows.forEach(r => {
      const hay = r.dataset.search || '';
      const match = !query || hay.includes(query);
      r.hidden = !match;
      if (match) {
        anyVisible = true;
        groupHasVisible.set(r.dataset.group, true);
      }
    });
    kbGroups.forEach(g => {
      g.hidden = !groupHasVisible.get(g.dataset.group);
    });
    if (kbEmpty) kbEmpty.hidden = anyVisible;
  };

  on(kbSearch, 'input', (e) => filterKeybinds(e.target.value));

  // '/' focuses search (unless already in an input)
  on(document, 'keydown', (e) => {
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT' && !e.metaKey && !e.ctrlKey) {
      e.preventDefault();
      kbSearch && kbSearch.focus();
      kbSearch && kbSearch.select();
    }
  });

  // ────────────────────────────────────────────────────────────
  // 3. Role roster filter
  // ────────────────────────────────────────────────────────────
  const ROLE_GROUPS = {
    starter:    new Set(['RFL','AR','GRN']),
    leadership: new Set(['SL','FTL','GTL/HTL']),
    weapons:    new Set(['MG','AT','HAT','GTL/HTL','AR']),
  };
  const roleCards = $$('.role-card');
  const rolFilters = $$('.rfltr');

  const applyRoleFilter = (key) => {
    rolFilters.forEach(b => b.classList.toggle('active', b.dataset.filter === key));
    roleCards.forEach(card => {
      if (key === 'all') {
        card.hidden = false;
        return;
      }
      const set = ROLE_GROUPS[key];
      card.hidden = !(set && set.has(card.dataset.role));
    });
  };

  rolFilters.forEach(b => on(b, 'click', () => applyRoleFilter(b.dataset.filter)));

  // Click-to-expand role cards (toggle a .expanded class)
  roleCards.forEach(card => {
    on(card, 'click', () => card.classList.toggle('expanded'));
    on(card, 'keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        card.classList.toggle('expanded');
      }
    });
  });

  // ────────────────────────────────────────────────────────────
  // 4. Health-state flow + grace timer
  // ────────────────────────────────────────────────────────────
  const hsSteps  = $$('.hs-step');
  const hsPanels = $$('.hs-panel');
  let graceTimer = null;
  let graceRemaining = 300;

  const stopGrace = () => {
    if (graceTimer) {
      clearInterval(graceTimer);
      graceTimer = null;
    }
  };

  const startGrace = () => {
    stopGrace();
    graceRemaining = 300;
    const bar  = document.querySelector('.hs-panel[data-panel="grace"] .grace-bar');
    const text = document.querySelector('.hs-panel[data-panel="grace"] .grace-text');
    if (bar) bar.style.transform = 'scaleX(1)';
    if (text) text.textContent = '300 SEC TO STABILIZE';
    graceTimer = setInterval(() => {
      graceRemaining -= 1;
      if (graceRemaining <= 0) {
        stopGrace();
        if (text) text.textContent = '0 SEC — KIA';
        // auto-advance to dead
        setActiveHealthState('dead');
        return;
      }
      if (bar)  bar.style.transform = `scaleX(${graceRemaining/300})`;
      if (text) text.textContent = `${graceRemaining} SEC TO STABILIZE`;
    }, 1000);
  };

  const setActiveHealthState = (key) => {
    hsSteps.forEach(b => b.classList.toggle('active', b.dataset.state === key));
    hsPanels.forEach(p => { p.hidden = p.dataset.panel !== key; });
    if (key === 'grace') startGrace();
    else stopGrace();
  };

  hsSteps.forEach(b => on(b, 'click', () => setActiveHealthState(b.dataset.state)));
  // Initialize: first state visible, others hidden — already in HTML
  setActiveHealthState('ambulatory');

  // ────────────────────────────────────────────────────────────
  // 5. Checklist tabs (basic / medic)
  // ────────────────────────────────────────────────────────────
  const clTabs = $$('.cl-tab');
  const clLists = $$('.checklist');
  clTabs.forEach(t => on(t, 'click', () => {
    const k = t.dataset.cl;
    clTabs.forEach(b => b.classList.toggle('active', b.dataset.cl === k));
    clLists.forEach(l => { l.hidden = l.dataset.cl !== k; });
  }));

  // ────────────────────────────────────────────────────────────
  // 6. Faction tabs
  // ────────────────────────────────────────────────────────────
  const facTabs = $$('.fac-tab');
  const facPanels = $$('.fac-panel');
  facTabs.forEach(t => on(t, 'click', () => {
    const k = t.dataset.fac;
    facTabs.forEach(b => b.classList.toggle('active', b.dataset.fac === k));
    facPanels.forEach(p => p.classList.toggle('active', p.dataset.panel === k));
  }));

  // ────────────────────────────────────────────────────────────
  // 7. Mode toggle (paper)
  // ────────────────────────────────────────────────────────────
  const modeBtn = $('#mode-toggle');
  const togglePaper = () => {
    const cur = document.documentElement.getAttribute('data-mode');
    const next = cur === 'paper' ? 'dark' : 'paper';
    document.documentElement.setAttribute('data-mode', next);
    if (modeBtn) modeBtn.setAttribute('aria-pressed', next === 'paper' ? 'true' : 'false');
    try { localStorage.setItem('bellum-mode', next); } catch(_) {}
  };
  on(modeBtn, 'click', togglePaper);
  // Restore saved mode
  try {
    const saved = localStorage.getItem('bellum-mode');
    if (saved === 'paper') {
      document.documentElement.setAttribute('data-mode','paper');
      if (modeBtn) modeBtn.setAttribute('aria-pressed','true');
    }
  } catch(_) {}

  // ────────────────────────────────────────────────────────────
  // 8. Print button
  // ────────────────────────────────────────────────────────────
  on($('#print-btn'), 'click', () => window.print());

  // ────────────────────────────────────────────────────────────
  // 9. Help panel (?)
  // ────────────────────────────────────────────────────────────
  const helpPanel = $('#help-panel');
  const helpBtn   = $('#help-toggle');
  const helpClose = $('#help-close');
  const toggleHelp = (force) => {
    if (!helpPanel) return;
    const willOpen = typeof force === 'boolean' ? force : helpPanel.hidden;
    helpPanel.hidden = !willOpen;
    if (helpBtn) helpBtn.setAttribute('aria-pressed', willOpen ? 'true':'false');
  };
  on(helpBtn, 'click', () => toggleHelp());
  on(helpClose, 'click', () => toggleHelp(false));
  on(helpPanel, 'click', (e) => { if (e.target === helpPanel) toggleHelp(false); });

  // ────────────────────────────────────────────────────────────
  // 10. Keyboard navigation
  // ────────────────────────────────────────────────────────────
  const jumpRelative = (delta) => {
    // figure out current chapter from active toc link
    const active = $('.toc-list a.active');
    let cur = active ? parseInt(active.dataset.jump, 10) : 1;
    let next = Math.max(1, Math.min(13, cur + delta));
    const target = document.getElementById(`ch-${next}`);
    if (target) {
      target.scrollIntoView({behavior:'smooth', block:'start'});
      setActiveChapter(next);
    }
  };

  on(document, 'keydown', (e) => {
    // Don't intercept while typing in inputs
    if (document.activeElement && (document.activeElement.tagName === 'INPUT' || document.activeElement.tagName === 'TEXTAREA')) {
      if (e.key === 'Escape') document.activeElement.blur();
      return;
    }
    if (e.metaKey || e.ctrlKey || e.altKey) return;

    switch (e.key) {
      case 'j': case 'J': case 'ArrowDown':
        if (e.target === document.body) { e.preventDefault(); jumpRelative(1); }
        break;
      case 'k': case 'K': case 'ArrowUp':
        if (e.target === document.body) { e.preventDefault(); jumpRelative(-1); }
        break;
      case '?':
        e.preventDefault(); toggleHelp(); break;
      case 'p': case 'P':
        e.preventDefault(); togglePaper(); break;
      case 'Escape':
        if (helpPanel && !helpPanel.hidden) { e.preventDefault(); toggleHelp(false); }
        break;
    }
  });

  // ────────────────────────────────────────────────────────────
  // 11. Misc — initial active state, image error fallbacks
  // ────────────────────────────────────────────────────────────
  // If we land on the page with no scroll, mark chapter 1 active
  setActiveChapter(1);

  // Image error → swap to a tiny SVG placeholder so the layout doesn't break
  $$('img').forEach(img => {
    on(img, 'error', () => {
      img.style.opacity = '0.25';
      img.alt = `[missing: ${img.getAttribute('src')}]`;
    });
  });

})();
