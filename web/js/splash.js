(() => {
  const splash = document.getElementById('splash');
  const params = new URLSearchParams(window.location.search);
  const forced = params.get('splash') === '1';
  const suppressed = params.get('nosplash') === '1';
  const sessionKey = 'relaydrop-splash-seen';

  if (suppressed || (!forced && sessionStorage.getItem(sessionKey) === '1')) {
    splash.remove();
    return;
  }

  sessionStorage.setItem(sessionKey, '1');

  const body = document.body;
  const bar = splash.querySelector('.splash-bar');
  const segments = Array.from(splash.querySelectorAll('.splash-segment'));
  const caption = splash.querySelector('.splash-caption');
  const timers = [];
  let active = true;

  const removeSkipListeners = () => {
    document.removeEventListener('click', skip);
    document.removeEventListener('keydown', onKeydown);
  };

  const clearTimers = () => {
    timers.forEach((timer) => window.clearTimeout(timer));
    timers.length = 0;
  };

  const skip = () => {
    if (!active) return;
    active = false;
    clearTimers();
    removeSkipListeners();
    body.classList.remove('splash-active');
    splash.remove();
  };

  const onKeydown = (event) => {
    if (event.key === 'Enter' || event.key === 'Escape') {
      event.preventDefault();
      skip();
    }
  };

  const schedule = (callback, delay) => {
    timers.push(window.setTimeout(callback, delay));
  };

  const fadeOut = (immediate = false) => {
    if (!active) return;
    active = false;
    clearTimers();
    removeSkipListeners();
    body.classList.remove('splash-active');
    splash.classList.add('is-fading');
    window.setTimeout(() => splash.remove(), immediate ? 0 : 300);
  };

  body.classList.add('splash-active');
  document.addEventListener('click', skip);
  document.addEventListener('keydown', onKeydown);

  const start = async () => {
    await document.fonts.ready;
    if (!active) return;

    splash.classList.add('splash-started');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (reducedMotion) {
      // Reduced motion shows the completed bar without falling packets.
      segments.forEach((segment) => segment.classList.add('is-filled'));
      bar.classList.add('is-delivered');
      bar.setAttribute('aria-valuenow', String(segments.length));
      caption.textContent = 'Delivered';
      schedule(() => fadeOut(true), 800);
      return;
    }

    segments.forEach((segment, index) => {
      const packet = document.createElement('span');
      packet.className = 'splash-packet';
      packet.setAttribute('aria-hidden', 'true');
      packet.style.animationDelay = `${400 + index * 90}ms`;
      packet.addEventListener('animationend', () => {
        if (!active) return;
        segment.classList.add('is-filled', 'is-landed');
        packet.remove();
        const delivered = Math.min(
          segments.length,
          Number(bar.getAttribute('aria-valuenow')) + 1
        );
        bar.setAttribute('aria-valuenow', String(delivered));
      }, { once: true });
      segment.append(packet);
    });

    schedule(() => {
      segments.forEach((segment) => segment.classList.add('is-filled'));
      bar.classList.add('is-delivered');
      bar.setAttribute('aria-valuenow', String(segments.length));
      caption.textContent = 'Delivered';
    }, 2600);
    schedule(fadeOut, 3000);
  };

  start();
})();
