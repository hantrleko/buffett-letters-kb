import { get, set } from 'idb-keyval';

export type Highlight = { pid: string; letterId: string; color: string; note?: string; createdAt: number; updatedAt: number; text?: string };
export type Bookmark = { pid?: string; letterId: string; createdAt: number; title?: string };
export type Progress = { letterId: string; lastPid: string; percent: number; readAt: number; done: boolean };
export type CardState = { entityId: string; box: number; due: number; updatedAt?: number };
export type StoreDump = { highlights: Highlight[]; bookmarks: Bookmark[]; progress: Progress[]; cards: CardState[] };

const keys = { highlights: 'm5-highlights', bookmarks: 'm5-bookmarks', progress: 'm5-progress', cards: 'm5-cards' };
const empty = { highlights: [], bookmarks: [], progress: [], cards: [] } as StoreDump;

async function read<K extends keyof StoreDump>(kind: K): Promise<StoreDump[K]> {
  return ((await get(keys[kind])) as StoreDump[K] | undefined) ?? ([] as StoreDump[K]);
}
async function write<K extends keyof StoreDump>(kind: K, value: StoreDump[K]) { await set(keys[kind], value); }

export async function getHighlights() { return read('highlights'); }
export async function saveHighlight(item: Omit<Highlight, 'createdAt' | 'updatedAt'>) {
  const rows = await read('highlights');
  const now = Date.now();
  const old = rows.find((x) => x.pid === item.pid);
  const next = { ...old, ...item, createdAt: old?.createdAt ?? now, updatedAt: now } as Highlight;
  await write('highlights', [...rows.filter((x) => x.pid !== item.pid), next] as StoreDump['highlights']);
}
export async function removeHighlight(pid: string) { await write('highlights', (await read('highlights')).filter((x) => x.pid !== pid) as StoreDump['highlights']); }

export async function getBookmarks() { return read('bookmarks'); }
export async function toggleBookmark(item: Omit<Bookmark, 'createdAt'>) {
  const rows = await read('bookmarks');
  const key = (x: Bookmark) => x.pid ?? x.letterId;
  const id = item.pid ?? item.letterId;
  if (rows.some((x) => key(x) === id)) await write('bookmarks', rows.filter((x) => key(x) !== id) as StoreDump['bookmarks']);
  else await write('bookmarks', [...rows, { ...item, createdAt: Date.now() }] as StoreDump['bookmarks']);
}

export async function getProgress() { return read('progress'); }
export async function saveProgress(item: Progress) {
  const rows = await read('progress');
  await write('progress', [...rows.filter((x) => x.letterId !== item.letterId), item] as StoreDump['progress']);
}

export async function getCards() { return read('cards'); }
export async function saveCard(item: CardState) {
  const rows = await read('cards');
  await write('cards', [...rows.filter((x) => x.entityId !== item.entityId), item] as StoreDump['cards']);
}

export async function exportAll(): Promise<StoreDump> {
  return { highlights: await read('highlights'), bookmarks: await read('bookmarks'), progress: await read('progress'), cards: await read('cards') };
}
function mergeBy<T>(a: T[], b: T[], key: (x: T) => string) {
  const map = new Map<string, T>();
  for (const x of [...a, ...b]) map.set(key(x), x);
  return [...map.values()];
}
export async function importAll(data: Partial<StoreDump>) {
  const cur = await exportAll();
  await write('highlights', mergeBy(cur.highlights, data.highlights ?? [], (x) => x.pid) as StoreDump['highlights']);
  await write('bookmarks', mergeBy(cur.bookmarks, data.bookmarks ?? [], (x) => x.pid ?? x.letterId) as StoreDump['bookmarks']);
  await write('progress', mergeBy(cur.progress, data.progress ?? [], (x) => x.letterId) as StoreDump['progress']);
  await write('cards', mergeBy(cur.cards, data.cards ?? [], (x) => x.entityId) as StoreDump['cards']);
}
export async function exportMarkdown(letterTitles: Record<string, string> = {}) {
  const rows = (await read('highlights')).sort((a, b) => a.letterId.localeCompare(b.letterId) || a.pid.localeCompare(b.pid));
  let current = '';
  const lines = ['# 巴菲特股东信笔记', ''];
  for (const x of rows) {
    if (x.letterId !== current) { current = x.letterId; lines.push('', `## ${letterTitles[current] ?? current}`, ''); }
    lines.push(`- **${x.pid}**（${x.color}）`, `  > ${(x.text ?? '').replace(/\n/g, ' ')}`);
    if (x.note) lines.push(`  笔记：${x.note}`);
  }
  return lines.join('\n') + '\n';
}
export { empty as emptyStore };
