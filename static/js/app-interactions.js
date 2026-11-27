/**
 * ⚡ AgriAI Precision Vector Interaction Engine
 * Architecture inspired by Motion (motion.dev), 21st.dev, and Magic UI
 * Clean, tactile, engineering-grade vector micro-interactions.
 */

(function () {
    'use strict';

    const isTouchDevice = window.matchMedia('(pointer: coarse)').matches || 
                          ('ontouchstart' in window) || 
                          navigator.maxTouchPoints > 0;

    // ─────────────────────────────────────────────────────────────
    // 1. PRECISION VECTOR MOTION CURSOR (SPRING PHYSICS)
    // ─────────────────────────────────────────────────────────────
    if (!isTouchDevice && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        let dot = document.querySelector('.cursor-dot');
        let follower = document.querySelector('.cursor-follower');

        if (!dot) {
            dot = document.createElement('div');
            dot.className = 'cursor-dot';
            document.body.appendChild(dot);
        }

        if (!follower) {
            follower = document.createElement('div');
            follower.className = 'cursor-follower';
            follower.innerHTML = `
                <span class="cursor-corner tl"></span>
                <span class="cursor-corner tr"></span>
                <span class="cursor-corner bl"></span>
                <span class="cursor-corner br"></span>
                <span class="cursor-badge"></span>
            `;
            document.body.appendChild(follower);
        }

        const badge = follower.querySelector('.cursor-badge');

        let mouseX = -100;
        let mouseY = -100;
        let followerX = -100;
        let followerY = -100;
        let isVisible = false;
        let hoveredMagnetEl = null;

        window.addEventListener('mousemove', (e) => {
            mouseX = e.clientX;
            mouseY = e.clientY;

            if (!isVisible) {
                isVisible = true;
                dot.style.opacity = '1';
                follower.style.opacity = '1';
            }

            dot.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0)`;

            // Update CSS coordinates for vector card specular tracking
            document.documentElement.style.setProperty('--cursor-x', `${mouseX}px`);
            document.documentElement.style.setProperty('--cursor-y', `${mouseY}px`);
        }, { passive: true });

        // Motion spring physics loop (stiffness: 0.18 for tactile precision)
        function renderCursor() {
            if (isVisible) {
                if (hoveredMagnetEl) {
                    const rect = hoveredMagnetEl.getBoundingClientRect();
                    const targetX = rect.left + rect.width / 2;
                    const targetY = rect.top + rect.height / 2;
                    followerX += (targetX - followerX) * 0.24;
                    followerY += (targetY - followerY) * 0.24;
                } else {
                    followerX += (mouseX - followerX) * 0.18;
                    followerY += (mouseY - followerY) * 0.18;
                }

                follower.style.transform = `translate3d(${followerX}px, ${followerY}px, 0)`;
            }
            requestAnimationFrame(renderCursor);
        }
        requestAnimationFrame(renderCursor);

        // Vector Viewfinder Hover States
        document.addEventListener('mouseover', (e) => {
            const target = e.target;

            // Inputs -> Vector Precision Crosshair
            if (target.matches('input, select, textarea') || target.closest('input, select, textarea')) {
                dot.classList.add('cursor-crosshair');
                follower.classList.add('cursor-input-mode');
                follower.classList.remove('show-brackets');
                return;
            }

            // Buttons & Navigation Items -> Magnetic Viewfinder
            const btn = target.closest('.btn-glow, .btn-glass, .btn-danger-glass, .nav-item, .topbar-btn, .luxury-demo-btn');
            if (btn) {
                follower.classList.add('cursor-btn-mode', 'show-brackets');
                hoveredMagnetEl = btn;
                if (badge) badge.textContent = btn.classList.contains('btn-glow') ? 'RUN' : 'SELECT';
                return;
            }

            // Vector Metric Cards -> Viewfinder Box
            const card = target.closest('.stat-card, .sensor-live-card, .border-beam-card, .dashboard-hero-card, .card-glass');
            if (card) {
                follower.classList.add('cursor-card-mode', 'show-brackets');
                if (badge) badge.textContent = 'INSPECT';
                return;
            }
        });

        document.addEventListener('mouseout', (e) => {
            const target = e.target;
            if (target.matches('input, select, textarea') || target.closest('input, select, textarea')) {
                dot.classList.remove('cursor-crosshair');
                follower.classList.remove('cursor-input-mode');
            }

            const btn = target.closest('.btn-glow, .btn-glass, .btn-danger-glass, .nav-item, .topbar-btn, .luxury-demo-btn');
            if (btn) {
                follower.classList.remove('cursor-btn-mode');
                hoveredMagnetEl = null;
            }

            const card = target.closest('.stat-card, .sensor-live-card, .border-beam-card, .dashboard-hero-card, .card-glass');
            if (card) {
                follower.classList.remove('cursor-card-mode');
            }

            follower.classList.remove('show-brackets');
            if (badge) badge.textContent = '';
        });

        // Tactile Click Shockwave
        window.addEventListener('mousedown', (e) => {
            follower.classList.add('cursor-click');
            createVectorRipple(e.clientX, e.clientY);
        });

        window.addEventListener('mouseup', () => {
            follower.classList.remove('cursor-click');
        });

        function createVectorRipple(x, y) {
            const ripple = document.createElement('div');
            ripple.className = 'vector-click-ripple';
            ripple.style.left = `${x}px`;
            ripple.style.top = `${y}px`;
            document.body.appendChild(ripple);
            ripple.addEventListener('animationend', () => ripple.remove());
        }
    }

    // ─────────────────────────────────────────────────────────────
    // 2. VECTOR CARD SPECULAR HIGHLIGHTS (21st.dev)
    // ─────────────────────────────────────────────────────────────
    const vectorCards = document.querySelectorAll('.card-glass, .glass-card, .stat-card, .sensor-live-card, .border-beam-card, .luxury-auth-card');
    vectorCards.forEach((card) => {
        card.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;
            card.style.setProperty('--mouse-x', `${x}px`);
            card.style.setProperty('--mouse-y', `${y}px`);
        }, { passive: true });
    });

    // ─────────────────────────────────────────────────────────────
    // 3. DYNAMIC SLIDER TRACK GRADIENTS
    // ─────────────────────────────────────────────────────────────
    function updateSliderTrack(slider) {
        const min = parseFloat(slider.min) || 0;
        const max = parseFloat(slider.max) || 100;
        const val = parseFloat(slider.value) || 0;
        const percentage = ((val - min) / (max - min)) * 100;
        slider.style.background = `linear-gradient(to right, #10b981 0%, #34d399 ${percentage}%, rgba(255, 255, 255, 0.08) ${percentage}%, rgba(255, 255, 255, 0.08) 100%)`;
    }

    document.querySelectorAll('input[type="range"]').forEach((slider) => {
        updateSliderTrack(slider);
        slider.addEventListener('input', () => updateSliderTrack(slider));
    });

    // ─────────────────────────────────────────────────────────────
    // 4. ANIMATED STAT COUNTERS
    // ─────────────────────────────────────────────────────────────
    function animateCounters() {
        const counters = document.querySelectorAll('.stat-value');
        counters.forEach((el) => {
            const raw = el.textContent.trim();
            const hasPercent = raw.includes('%');
            const target = parseFloat(raw.replace(/[^0-9.]/g, ''));
            if (isNaN(target)) return;

            let start = 0;
            const duration = 1000;
            const startTime = performance.now();
            const isFloat = raw.includes('.');

            function step(currentTime) {
                const elapsed = currentTime - startTime;
                const progress = Math.min(elapsed / duration, 1);
                // Ease out cubic
                const easeProgress = 1 - Math.pow(1 - progress, 3);
                const current = start + (target - start) * easeProgress;

                el.textContent = (isFloat ? current.toFixed(1) : Math.round(current)) + (hasPercent ? '%' : '');

                if (progress < 1) {
                    requestAnimationFrame(step);
                } else {
                    el.textContent = raw;
                }
            }
            requestAnimationFrame(step);
        });
    }

    if (document.readyState === 'complete' || document.readyState === 'interactive') {
        setTimeout(animateCounters, 150);
    } else {
        document.addEventListener('DOMContentLoaded', () => setTimeout(animateCounters, 150));
    }

    // ─────────────────────────────────────────────────────────────
    // 5. GLOBAL KEYBOARD ESC
    // ─────────────────────────────────────────────────────────────
    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const sidebar = document.getElementById('sidebar');
            const overlay = document.getElementById('sidebarOverlay');
            if (sidebar && sidebar.classList.contains('show')) {
                sidebar.classList.remove('show');
                if (overlay) overlay.classList.remove('show');
            }
        }
    });

})();
