(() => {
  const decks = document.querySelectorAll('[data-deck]');
  for (const deck of decks) {
    const screen = deck.querySelector('.video-screen');
    const video = screen.querySelector('video');
    const scan = deck.querySelector('[data-scanlines]');
    const chips = [...deck.querySelectorAll('[data-chapter]')];
    const note = deck.querySelector('[role=status]');
    const preferred = () => { try { return localStorage.getItem(location.pathname + ':scanlines') === 'on'; } catch { return false; } };
    const setScan = (on) => {
      screen.classList.toggle('scanlines', on);
      scan.setAttribute('aria-pressed', String(on));
      scan.textContent = on ? 'Scanlines: on' : 'Scanlines: off';
    };
    setScan(preferred());
    scan.addEventListener('click', () => {
      const on = scan.getAttribute('aria-pressed') !== 'true';
      setScan(on);
      try { localStorage.setItem(location.pathname + ':scanlines', on ? 'on' : 'off'); } catch {}
    });
    const seek = (seconds) => {
      if (!Number.isFinite(seconds)) return;
      const move = () => {
        video.currentTime = Math.min(seconds, Math.max(0, video.duration - .15));
        video.play().catch(() => {});
      };
      if (video.readyState >= 1) move();
      else { video.addEventListener('loadedmetadata', move, {once:true}); video.load(); }
    };
    chips.forEach((chip) => chip.addEventListener('click', () => {
      seek(Number(chip.dataset.chapter));
      note.textContent = 'Jumped to ' + chip.textContent + '.';
    }));
    video.addEventListener('timeupdate', () => {
      const active = chips.filter(chip => Number(chip.dataset.chapter) <= video.currentTime + 0.04).at(-1);
      for (const chip of chips) {
        if (chip === active) chip.setAttribute('aria-current', 'true');
        else chip.removeAttribute('aria-current');
      }
    });
    deck.querySelector('.deck-controls').hidden = false;
  }
})();
