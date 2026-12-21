import { topics } from './i18n.js'
const terms = (s) => s.normalize('NFKC').toLowerCase().trim()
export const searchText = (p) =>
  terms(
    [
      p.title,
      ...p.authors,
      p.venue,
      p.abstract,
      ...p.tags,
      ...p.tags.map((tag) => topics[tag]),
      ...p.hints,
      ...p.resources.flatMap((r) => [r.name, r.desc]),
      p.url,
      p.source,
    ].join(' '),
  )

export function queryPapers(index, filters, saved) {
  const { q, tags, year, source, code, order, bookmarks } = filters
  const words = terms(q).split(/\s+/).filter(Boolean)
  return index
    .filter(
      ({ p, text }) =>
        (!bookmarks || saved.includes(p.title)) &&
        (!year || p.date.startsWith(year)) &&
        (!source || source === p.source) &&
        (!code || p.links.some((l) => l.name.includes('Code'))) &&
        (!tags.length || tags.some((t) => p.tags.includes(t))) &&
        words.every((w) => text.includes(w)),
    )
    .map((x) => x.p)
    .sort((a, b) => {
      let diff = 0
      if (order !== 'title') {
        if (!a.date || !b.date) return Number(!a.date) - Number(!b.date)
        diff = a.date.localeCompare(b.date) * (order === 'new' ? -1 : 1)
      }
      return diff || a.title.localeCompare(b.title)
    })
}
