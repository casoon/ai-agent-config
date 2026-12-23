/* Zeiger-Fallback für Projekte ohne prop-for-that.
   Schreibt dieselben Variablen wie prop-for-that `pointer-local`
   (--live-local-pointer-x-ratio / -y-ratio / -inside) auf jedes Element mit
   data-props-for="pointer-local" — motion.css bleibt dadurch unverändert.
   Einbau: als <script is:inline data-astro-rerun> neben <Motion />, nur auf
   Seiten mit Zeiger-Effekten. Ein Listener, ein rAF pro Frame. */
(function () {
  var w = window, d = document;
  if (typeof w.__motionPointerCleanup === 'function') w.__motionPointerCleanup();
  if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var px = 0, py = 0, target = null, queued = 0, last = null;
  function frame() {
    queued = 0;
    var el = target && target.closest ? target.closest('[data-props-for~="pointer-local"]') : null;
    if (last && last !== el) last.style.setProperty('--live-local-pointer-inside', '0');
    if (el) {
      var r = el.getBoundingClientRect();
      el.style.setProperty('--live-local-pointer-x-ratio', ((px - r.left) / r.width).toFixed(3));
      el.style.setProperty('--live-local-pointer-y-ratio', ((py - r.top) / r.height).toFixed(3));
      el.style.setProperty('--live-local-pointer-inside', '1');
    }
    last = el;
  }
  function move(e) {
    px = e.clientX;
    py = e.clientY;
    target = e.target;
    if (!queued) queued = requestAnimationFrame(frame);
  }
  function leave() {
    target = null;
    if (!queued) queued = requestAnimationFrame(frame);
  }
  d.addEventListener('pointermove', move, { passive: true });
  d.documentElement.addEventListener('pointerleave', leave);
  w.__motionPointerCleanup = function () {
    d.removeEventListener('pointermove', move);
    d.documentElement.removeEventListener('pointerleave', leave);
    if (queued) cancelAnimationFrame(queued);
    w.__motionPointerCleanup = null;
  };
})();
