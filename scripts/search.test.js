import { test } from 'node:test'
import assert from 'node:assert/strict'
import { queryPapers, searchText } from '../src/search.js'
const paper = {
  title: 'Depression with LLMs',
  date: '2025-11',
  venue: 'ACL',
  authors: ['Lin'],
  tags: ['临床评估'],
  hints: [],
  source: 'README',
  links: [{ name: 'Code' }],
  resources: [],
}
const index = [
  paper,
  { ...paper, title: 'Stress', date: '2026-05-02', tags: ['多模态'], links: [], source: 'PubMed' },
].map((p) => ({ p, text: searchText(p) }))
const query = (f = {}) =>
  queryPapers(index, { q: '', order: 'new', tags: [], ...f }, [paper.title]).map((p) => p.title)
test('sort by publication', () => {
  assert.deepEqual(query(), ['Stress', paper.title])
  assert.deepEqual(query({ order: 'old' }), [paper.title, 'Stress'])
})
test('intersect fields, union topics', () => {
  assert.deepEqual(query({ q: 'LIN 临床', year: '2025', code: true }), [paper.title])
  assert.deepEqual(query({ source: 'PubMed', tags: ['临床评估', '多模态'] }), ['Stress'])
  assert.deepEqual(query({ year: '2026', code: true }), [])
  assert.deepEqual(query({ bookmarks: true }), [paper.title])
})
test('search by either language without changing active topic filters', () => {
  for (const q of ['临床评估', 'Clinical assessment']) {
    assert.deepEqual(query({ q, tags: ['临床评估'] }), [paper.title])
  }
})
