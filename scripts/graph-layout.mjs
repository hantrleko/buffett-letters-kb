import fs from 'node:fs';
import Graph from 'graphology';
import forceAtlas2 from 'graphology-layout-forceatlas2';

const path = 'content/data/graph.json';
const data = JSON.parse(fs.readFileSync(path, 'utf8'));
const gravity = Number(process.argv[2] ?? 0.35);
const scalingRatio = Number(process.argv[3] ?? 18);
const iterations = Number(process.argv[4] ?? 500);

const degree = new Map(data.nodes.map((n) => [n.id, 0]));
for (const e of data.edges) {
  degree.set(e.source, (degree.get(e.source) ?? 0) + 1);
  degree.set(e.target, (degree.get(e.target) ?? 0) + 1);
}

const connected = data.nodes.filter((n) => (degree.get(n.id) ?? 0) > 0);
const isolated = data.nodes.filter((n) => (degree.get(n.id) ?? 0) === 0);
const graph = new Graph();
connected.forEach((n, i) => {
  const angle = i * 2.399963229728653;
  const radius = 20 + (i % 13) * 3;
  graph.addNode(n.id, {
    x: Math.cos(angle) * radius,
    y: Math.sin(angle) * radius,
    size: 5 + Math.sqrt(Math.max(1, n.letterCount)),
  });
});
for (const e of data.edges) graph.addEdge(e.source, e.target, { weight: e.weight });

forceAtlas2.assign(graph, {
  iterations,
  getEdgeWeight: 'weight',
  settings: {
    adjustSizes: true,
    barnesHutOptimize: true,
    linLogMode: true,
    gravity,
    scalingRatio,
    slowDown: 3,
  },
});

const coords = new Map();
graph.forEachNode((id, attrs) => coords.set(id, { x: attrs.x, y: attrs.y }));
const xs = [...coords.values()].map((p) => p.x);
const ys = [...coords.values()].map((p) => p.y);
const minX = Math.min(...xs), maxX = Math.max(...xs);
const minY = Math.min(...ys), maxY = Math.max(...ys);
const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
const spanX = Math.max(1, maxX - minX), spanY = Math.max(1, maxY - minY);
const baseRadius = Math.max(spanX, spanY) * 0.62 + 30;

isolated.forEach((n, i) => {
  const angle = -Math.PI / 2 + (i / isolated.length) * Math.PI * 2;
  coords.set(n.id, {
    x: cx + Math.cos(angle) * baseRadius * (spanX / Math.max(spanX, spanY)),
    y: cy + Math.sin(angle) * baseRadius * (spanY / Math.max(spanX, spanY)),
  });
});

for (const n of data.nodes) {
  const p = coords.get(n.id);
  n.x = Number(p.x.toFixed(3));
  n.y = Number(p.y.toFixed(3));
}
fs.writeFileSync(path, JSON.stringify(data, null, 0) + '\n');

const all = [...coords.values()];
const ax = all.map((p) => p.x), ay = all.map((p) => p.y);
let nearest = Infinity, totalNearest = 0;
for (let i = 0; i < all.length; i++) {
  let best = Infinity;
  for (let j = 0; j < all.length; j++) {
    if (i === j) continue;
    best = Math.min(best, Math.hypot(all[i].x - all[j].x, all[i].y - all[j].y));
  }
  nearest = Math.min(nearest, best);
  totalNearest += best;
}
console.log(JSON.stringify({
  gravity,
  scalingRatio,
  iterations,
  connected: connected.length,
  isolated: isolated.length,
  connectedSpan: [Math.round(spanX), Math.round(spanY)],
  ringRadius: Math.round(baseRadius),
  fullSpan: [Math.round(Math.max(...ax) - Math.min(...ax)), Math.round(Math.max(...ay) - Math.min(...ay))],
  nearest: Number(nearest.toFixed(2)),
  meanNearest: Number((totalNearest / all.length).toFixed(2)),
}));
