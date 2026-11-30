export function resultLink(pageUrl, { x, y }) {
  const url = new URL(pageUrl);
  url.search = "";
  url.hash = `result=${x.toFixed(1)},${y.toFixed(1)}`;
  return url.href;
}

export function sharedCoordinates(hash) {
  const match = /^#result=(-?\d{1,2}\.\d),(-?\d{1,2}\.\d)$/.exec(hash);
  if (!match) return null;
  const [x, y] = match.slice(1).map(Number);
  return Math.abs(x) <= 10 && Math.abs(y) <= 10 ? { x, y } : null;
}
