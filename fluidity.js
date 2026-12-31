/* fluidity.js — Interactive Platform Fluidity Stage for fianchettochess.app
   Zero-dependency vanilla JS: sliding tab pill, crossfade/scale morph stage,
   per-platform sub-views, auto-advance with hover/focus/manual pause,
   touch swipe, WAI-ARIA keyboard nav, thumbnail filmstrip, and zoom lightbox. */
(function () {
  'use strict';

  var root = document.getElementById('fluidity-stage');
  if (!root) return;

  var tablist = root.querySelector('.fluidity-tablist');
  var pill = root.querySelector('.fluidity-pill');
  var tabs = Array.prototype.slice.call(root.querySelectorAll('.fluidity-tab'));
  var panels = Array.prototype.slice.call(root.querySelectorAll('.fluidity-panel'));
  var thumbs = Array.prototype.slice.call(root.querySelectorAll('.fluidity-thumb'));
  var prevBtn = root.querySelector('.fluidity-prev');
  var nextBtn = root.querySelector('.fluidity-next');
  var playBtn = root.querySelector('.fluidity-play-btn');
  var progressFill = root.querySelector('.fluidity-progress-fill');
  var viewport = root.querySelector('.fluidity-viewport');

  var platformNameEl = root.querySelector('.fluidity-platform-name');
  var toolkitBadgeEl = root.querySelector('.fluidity-toolkit-badge');
  var descEl = root.querySelector('.fluidity-meta-desc');
  var counterEl = root.querySelector('.fluidity-counter');
  var subtabsEl = root.querySelector('.fluidity-subtabs');
  var footerCaptionEl = root.querySelector('.fluidity-footer-caption');

  var lightbox = document.getElementById('fluidity-lightbox');
  var lbImg = lightbox ? lightbox.querySelector('.fluidity-lb-img') : null;
  var lbPlatform = lightbox ? lightbox.querySelector('.fluidity-lb-platform') : null;
  var lbToolkit = lightbox ? lightbox.querySelector('.fluidity-lb-toolkit') : null;
  var lbCaption = lightbox ? lightbox.querySelector('.fluidity-lb-caption') : null;
  var lbCounter = lightbox ? lightbox.querySelector('.fluidity-lb-counter') : null;
  var lbClose = lightbox ? lightbox.querySelector('.fluidity-lb-close') : null;
  var lbPrev = lightbox ? lightbox.querySelector('.fluidity-lb-prev') : null;
  var lbNext = lightbox ? lightbox.querySelector('.fluidity-lb-next') : null;

  var count = panels.length;
  if (!count || tabs.length !== count) return;

  var reducedMotionQuery = window.matchMedia
    ? window.matchMedia('(prefers-reduced-motion: reduce)')
    : null;
  var prefersReducedMotion = reducedMotionQuery ? reducedMotionQuery.matches : false;

  var durationMs = parseInt(root.getAttribute('data-autoplay'), 10) || 6500;
  var activeIndex = 0;
  var isPausedByUser = prefersReducedMotion;
  var isHovered = false;
  var isFocused = false;
  var isInViewport = true;
  var isLightboxOpen = false;
  var elapsedMs = 0;
  var lastFrameTime = 0;
  var rafId = null;

  // All zoomable shots across every platform & subview for lightbox stepping.
  var allShots = Array.prototype.slice.call(root.querySelectorAll('.fluidity-shot-btn'));
  var activeLightboxIndex = -1;
  var lastTriggerEl = null;

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  function isAutoplayRunning() {
    return (
      !isPausedByUser &&
      !isHovered &&
      !isFocused &&
      !isLightboxOpen &&
      isInViewport &&
      !document.hidden &&
      !prefersReducedMotion
    );
  }

  function updatePlayButton() {
    if (!playBtn) return;
    var paused = isPausedByUser || prefersReducedMotion;
    playBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
    playBtn.setAttribute('aria-label', paused ? 'Resume slideshow' : 'Pause slideshow');
    playBtn.setAttribute('title', paused ? 'Resume auto-advance' : 'Pause auto-advance');
    playBtn.classList.toggle('is-paused', paused);
  }

  function setProgress(ratio) {
    if (!progressFill) return;
    var clamped = Math.max(0, Math.min(1, ratio));
    progressFill.style.transform = 'scaleX(' + clamped.toFixed(4) + ')';
  }

  function positionPill(instant) {
    if (!pill || !tablist) return;
    var activeTab = tabs[activeIndex];
    if (!activeTab) return;

    if (instant || prefersReducedMotion) {
      pill.classList.add('no-transition');
    }
    pill.style.width = activeTab.offsetWidth + 'px';
    pill.style.transform = 'translateX(' + activeTab.offsetLeft + 'px)';

    if (!pill.classList.contains('is-ready')) {
      // Force layout before enabling transitions so first paint does not animate from 0.
      void pill.offsetWidth;
      pill.classList.add('is-ready');
    }
    if (instant || prefersReducedMotion) {
      void pill.offsetWidth;
      pill.classList.remove('no-transition');
    }
  }

  function scrollActiveTabIntoView() {
    if (!tablist) return;
    var activeTab = tabs[activeIndex];
    if (!activeTab) return;
    if (tablist.scrollWidth <= tablist.clientWidth + 2) return;

    var tabLeft = activeTab.offsetLeft;
    var tabRight = tabLeft + activeTab.offsetWidth;
    var viewLeft = tablist.scrollLeft;
    var viewRight = viewLeft + tablist.clientWidth;
    var pad = 16;

    if (tabLeft - pad < viewLeft) {
      tablist.scrollTo({
        left: Math.max(0, tabLeft - pad),
        behavior: prefersReducedMotion ? 'auto' : 'smooth'
      });
    } else if (tabRight + pad > viewRight) {
      tablist.scrollTo({
        left: tabRight + pad - tablist.clientWidth,
        behavior: prefersReducedMotion ? 'auto' : 'smooth'
      });
    }
  }

  function getActiveSubview(panel) {
    var subviews = panel.querySelectorAll('.fluidity-subview');
    if (!subviews.length) return null;
    return panel.querySelector('.fluidity-subview.is-sub-active') || subviews[0];
  }

  function syncMetadata(panel) {
    var activeSub = getActiveSubview(panel);
    var platform = panel.getAttribute('data-platform') || '';
    var toolkit = panel.getAttribute('data-toolkit') || '';
    var desc =
      (activeSub && activeSub.getAttribute('data-sub-desc')) ||
      panel.getAttribute('data-desc') ||
      '';
    var footer =
      (activeSub && activeSub.getAttribute('data-sub-footer')) ||
      panel.getAttribute('data-footer') ||
      '';

    if (platformNameEl) platformNameEl.textContent = platform;
    if (toolkitBadgeEl) toolkitBadgeEl.textContent = toolkit;
    if (descEl) descEl.textContent = desc;
    if (footerCaptionEl) footerCaptionEl.textContent = footer;
    if (counterEl) counterEl.textContent = pad2(activeIndex + 1) + ' / ' + pad2(count);
  }

  function selectSubview(panel, subIndex, manual) {
    var subviews = Array.prototype.slice.call(panel.querySelectorAll('.fluidity-subview'));
    if (!subviews.length) return;
    var target = Math.max(0, Math.min(subviews.length - 1, subIndex));

    subviews.forEach(function (sv, idx) {
      var active = idx === target;
      sv.classList.toggle('is-sub-active', active);
      sv.setAttribute('aria-hidden', active ? 'false' : 'true');
      var btns = sv.querySelectorAll('button');
      for (var i = 0; i < btns.length; i++) {
        btns[i].tabIndex = active ? 0 : -1;
      }
    });

    if (subtabsEl) {
      var pills = subtabsEl.querySelectorAll('.fluidity-subtab');
      for (var j = 0; j < pills.length; j++) {
        var isSel = j === target;
        pills[j].classList.toggle('is-active', isSel);
        pills[j].setAttribute('aria-pressed', isSel ? 'true' : 'false');
      }
    }

    syncMetadata(panel);
    if (manual) {
      pauseFromInteraction();
    }
  }

  function renderSubtabs(panel) {
    if (!subtabsEl) return;
    var subviews = Array.prototype.slice.call(panel.querySelectorAll('.fluidity-subview'));
    subtabsEl.innerHTML = '';

    if (subviews.length <= 1) {
      subtabsEl.hidden = true;
      return;
    }

    subtabsEl.hidden = false;
    var activeSub = getActiveSubview(panel);
    subviews.forEach(function (sv, idx) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'fluidity-subtab' + (sv === activeSub ? ' is-active' : '');
      btn.textContent = sv.getAttribute('data-sub-label') || 'View ' + (idx + 1);
      btn.setAttribute('aria-pressed', sv === activeSub ? 'true' : 'false');
      btn.addEventListener('click', function () {
        selectSubview(panel, idx, true);
      });
      subtabsEl.appendChild(btn);
    });
  }

  function pauseFromInteraction() {
    isPausedByUser = true;
    elapsedMs = 0;
    setProgress(0);
    updatePlayButton();
  }

  function syncPanelTabStops() {
    panels.forEach(function (panel, idx) {
      var isPanelActive = idx === activeIndex;
      var subviews = panel.querySelectorAll('.fluidity-subview');
      if (subviews.length > 1) {
        for (var i = 0; i < subviews.length; i++) {
          var subActive = isPanelActive && subviews[i].classList.contains('is-sub-active');
          subviews[i].setAttribute('aria-hidden', subActive ? 'false' : 'true');
          var sBtns = subviews[i].querySelectorAll('button');
          for (var j = 0; j < sBtns.length; j++) {
            sBtns[j].tabIndex = subActive ? 0 : -1;
          }
        }
      } else {
        var btns = panel.querySelectorAll('button');
        for (var k = 0; k < btns.length; k++) {
          btns[k].tabIndex = isPanelActive ? 0 : -1;
        }
      }
    });
  }

  function goTo(index, opts) {
    opts = opts || {};
    var nextIndex = ((index % count) + count) % count;
    activeIndex = nextIndex;

    tabs.forEach(function (tab, idx) {
      var active = idx === activeIndex;
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
      tab.tabIndex = active ? 0 : -1;
      tab.classList.toggle('is-active', active);
    });

    panels.forEach(function (panel, idx) {
      var active = idx === activeIndex;
      panel.classList.toggle('is-active', active);
      panel.setAttribute('aria-hidden', active ? 'false' : 'true');
      panel.tabIndex = active ? 0 : -1;
    });

    thumbs.forEach(function (thumb, idx) {
      var active = idx === activeIndex;
      thumb.classList.toggle('is-active', active);
      if (active) {
        thumb.setAttribute('aria-current', 'true');
      } else {
        thumb.removeAttribute('aria-current');
      }
    });

    var activePanel = panels[activeIndex];
    syncPanelTabStops();
    renderSubtabs(activePanel);
    syncMetadata(activePanel);
    positionPill(false);
    scrollActiveTabIntoView();

    elapsedMs = 0;
    lastFrameTime = performance.now();
    setProgress(0);

    if (opts.manual) {
      pauseFromInteraction();
    }
    if (opts.focusTab && tabs[activeIndex]) {
      tabs[activeIndex].focus();
    }
  }

  // ── Tab events & WAI-ARIA keyboard navigation ──────────────────────────
  tabs.forEach(function (tab, idx) {
    tab.addEventListener('click', function () {
      goTo(idx, { manual: true });
    });

    tab.addEventListener('keydown', function (e) {
      var target = null;
      if (e.key === 'ArrowRight') target = (idx + 1) % count;
      else if (e.key === 'ArrowLeft') target = (idx - 1 + count) % count;
      else if (e.key === 'Home') target = 0;
      else if (e.key === 'End') target = count - 1;

      if (target !== null) {
        e.preventDefault();
        goTo(target, { manual: true, focusTab: true });
      }
    });
  });

  // ── Filmstrip thumbnails ───────────────────────────────────────────────
  thumbs.forEach(function (thumb, idx) {
    thumb.addEventListener('click', function () {
      goTo(idx, { manual: true });
    });
  });

  // ── Prev / Next chevrons ───────────────────────────────────────────────
  if (prevBtn) {
    prevBtn.addEventListener('click', function () {
      goTo(activeIndex - 1, { manual: true });
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener('click', function () {
      goTo(activeIndex + 1, { manual: true });
    });
  }

  // ── Keyboard arrows when focus is inside the stage panel/viewport ──────
  root.addEventListener('keydown', function (e) {
    if (isLightboxOpen) return;
    if (e.target && e.target.closest && e.target.closest('.fluidity-tablist')) return;
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      goTo(activeIndex - 1, { manual: true });
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      goTo(activeIndex + 1, { manual: true });
    } else if (e.key === 'Home') {
      e.preventDefault();
      goTo(0, { manual: true });
    } else if (e.key === 'End') {
      e.preventDefault();
      goTo(count - 1, { manual: true });
    }
  });

  // ── Pause / Play toggle ────────────────────────────────────────────────
  if (playBtn) {
    playBtn.addEventListener('click', function () {
      if (prefersReducedMotion && isPausedByUser) {
        // Explicit user opt-in overrides default reduced-motion pause.
        prefersReducedMotion = false;
      }
      isPausedByUser = !isPausedByUser;
      lastFrameTime = performance.now();
      if (isPausedByUser) {
        setProgress(elapsedMs / durationMs);
      }
      updatePlayButton();
    });
  }

  // ── Hover & focus auto-pause ───────────────────────────────────────────
  root.addEventListener('mouseenter', function () {
    isHovered = true;
  });
  root.addEventListener('mouseleave', function () {
    isHovered = false;
    lastFrameTime = performance.now();
  });
  root.addEventListener('focusin', function () {
    isFocused = true;
  });
  root.addEventListener('focusout', function (e) {
    if (!root.contains(e.relatedTarget)) {
      isFocused = false;
      lastFrameTime = performance.now();
    }
  });

  // ── Touch swipe support on mobile ──────────────────────────────────────
  if (viewport) {
    var touchStartX = 0;
    var touchStartY = 0;
    var touchActive = false;

    viewport.addEventListener(
      'touchstart',
      function (e) {
        if (e.touches.length !== 1) return;
        touchStartX = e.touches[0].clientX;
        touchStartY = e.touches[0].clientY;
        touchActive = true;
      },
      { passive: true }
    );

    viewport.addEventListener(
      'touchend',
      function (e) {
        if (!touchActive || !e.changedTouches.length) return;
        touchActive = false;
        var dx = e.changedTouches[0].clientX - touchStartX;
        var dy = e.changedTouches[0].clientY - touchStartY;
        if (Math.abs(dx) > 42 && Math.abs(dx) > Math.abs(dy) * 1.2) {
          goTo(dx < 0 ? activeIndex + 1 : activeIndex - 1, { manual: true });
        }
      },
      { passive: true }
    );
  }

  // ── Lightbox (click-to-zoom) ───────────────────────────────────────────
  function renderLightbox(shotIndex) {
    if (!lightbox || !allShots.length) return;
    activeLightboxIndex = ((shotIndex % allShots.length) + allShots.length) % allShots.length;
    var shotBtn = allShots[activeLightboxIndex];
    var img = shotBtn.querySelector('img');
    var panel = shotBtn.closest('.fluidity-panel');
    if (!img) return;

    if (lbImg) {
      lbImg.src = img.getAttribute('src') || '';
      lbImg.alt = img.getAttribute('alt') || '';
    }
    if (lbPlatform) {
      lbPlatform.textContent = (panel && panel.getAttribute('data-platform')) || '';
    }
    if (lbToolkit) {
      lbToolkit.textContent = (panel && panel.getAttribute('data-toolkit')) || '';
    }
    if (lbCaption) {
      lbCaption.textContent =
        shotBtn.getAttribute('data-zoom-caption') ||
        img.getAttribute('alt') ||
        '';
    }
    if (lbCounter) {
      lbCounter.textContent = pad2(activeLightboxIndex + 1) + ' / ' + pad2(allShots.length);
    }
  }

  function openLightbox(shotBtn) {
    if (!lightbox) return;
    var idx = allShots.indexOf(shotBtn);
    if (idx === -1) return;

    lastTriggerEl = shotBtn;
    isLightboxOpen = true;
    pauseFromInteraction();
    renderLightbox(idx);
    lightbox.hidden = false;
    document.body.classList.add('fluidity-lb-open');
    if (lbClose) lbClose.focus();
  }

  function closeLightbox() {
    if (!lightbox || lightbox.hidden) return;
    lightbox.hidden = true;
    isLightboxOpen = false;
    document.body.classList.remove('fluidity-lb-open');
    if (lastTriggerEl && typeof lastTriggerEl.focus === 'function') {
      lastTriggerEl.focus();
    }
    lastTriggerEl = null;
  }

  allShots.forEach(function (shotBtn) {
    shotBtn.addEventListener('click', function () {
      openLightbox(shotBtn);
    });
  });

  if (lightbox) {
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox || e.target.classList.contains('fluidity-lb-backdrop')) {
        closeLightbox();
      }
    });
  }
  if (lbClose) lbClose.addEventListener('click', closeLightbox);
  if (lbPrev) {
    lbPrev.addEventListener('click', function () {
      renderLightbox(activeLightboxIndex - 1);
    });
  }
  if (lbNext) {
    lbNext.addEventListener('click', function () {
      renderLightbox(activeLightboxIndex + 1);
    });
  }

  document.addEventListener('keydown', function (e) {
    if (!isLightboxOpen) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      closeLightbox();
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      renderLightbox(activeLightboxIndex - 1);
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      renderLightbox(activeLightboxIndex + 1);
    }
  });

  // ── Viewport visibility & tab visibility ───────────────────────────────
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(
      function (entries) {
        if (!entries.length) return;
        isInViewport = entries[0].isIntersecting;
        if (isInViewport) {
          lastFrameTime = performance.now();
        }
      },
      { threshold: 0.2 }
    );
    observer.observe(root);
  }

  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) {
      lastFrameTime = performance.now();
    }
  });

  if (reducedMotionQuery && typeof reducedMotionQuery.addEventListener === 'function') {
    reducedMotionQuery.addEventListener('change', function (e) {
      prefersReducedMotion = e.matches;
      if (prefersReducedMotion) {
        isPausedByUser = true;
        setProgress(0);
      }
      updatePlayButton();
    });
  }

  // ── Pill resize & font-load sync ───────────────────────────────────────
  if ('ResizeObserver' in window && tablist) {
    var ro = new ResizeObserver(function () {
      positionPill(true);
    });
    ro.observe(tablist);
  } else {
    window.addEventListener('resize', function () {
      positionPill(true);
    });
  }

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(function () {
      positionPill(true);
    });
  }

  // ── Smooth auto-advance rAF loop ───────────────────────────────────────
  function tick(now) {
    if (!lastFrameTime) lastFrameTime = now;
    var delta = Math.min(now - lastFrameTime, 120);
    lastFrameTime = now;

    if (isAutoplayRunning()) {
      elapsedMs += delta;
      if (elapsedMs >= durationMs) {
        goTo((activeIndex + 1) % count, { manual: false });
      } else {
        setProgress(elapsedMs / durationMs);
      }
    }

    rafId = window.requestAnimationFrame(tick);
  }

  // ── Initial setup ──────────────────────────────────────────────────────
  syncPanelTabStops();
  renderSubtabs(panels[0]);
  syncMetadata(panels[0]);
  updatePlayButton();
  positionPill(true);
  setProgress(0);
  rafId = window.requestAnimationFrame(tick);
})();
