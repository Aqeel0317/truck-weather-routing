/** Call `draw` with a progress from 0 to 1. Returns a function that stops the animation. */
export function animate(duration: number, draw: (progress: number) => void): () => void {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    draw(1);
    return () => {};
  }

  const startedAt = performance.now();
  let frame = requestAnimationFrame(function step(now) {
    const progress = Math.min(Math.max(now - startedAt, 0) / duration, 1);
    draw(progress);
    if (progress < 1) frame = requestAnimationFrame(step);
  });
  return () => cancelAnimationFrame(frame);
}
