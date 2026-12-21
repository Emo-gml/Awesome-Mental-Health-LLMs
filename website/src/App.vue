<script setup>
import { computed, ref, reactive, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  Library,
  Bookmark,
  ArrowUpRight,
  Search,
  SlidersHorizontal,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  X,
  ExternalLink,
  CodeXml,
  RotateCcw,
  CalendarDays,
  FileText,
  ListFilter,
  ArrowDownUp,
  Check,
  SearchX,
  BookOpen,
  Link2,
  Layers,
  ArrowUp,
} from 'lucide-vue-next'
import { messages, topics } from './i18n.js'
import Garden from './Garden.vue'
import Citations from './Citations.vue'
import { searchText, queryPapers } from './search.js'
import { papers, sync } from './library.json'
const repo = 'https://github.com/Emo-gml/Awesome-Mental-Health-LLMs'
const index = papers.map((p) => ({ p, text: searchText(p) }))
const years = [...new Set(papers.map((p) => p.date.slice(0, 4)).filter(Boolean))].sort().reverse()
const requested = new URLSearchParams(location.search).get('lang')
let preference
try {
  preference = localStorage.getItem('mindlit-lang')
} catch {}
const language = ref(
  ['zh', 'en'].includes(requested)
    ? requested
    : document.documentElement.dataset.lang || (preference === 'en' ? 'en' : 'zh'),
)
const ui = computed(() => messages[language.value])
const tagName = (tag) => (language.value === 'en' ? topics[tag] || tag : tag)
const sources = computed(() => ({
  README: ui.value.curated,
  PubMed: 'PubMed · ' + ui.value.auto,
  arXiv: 'arXiv · ' + ui.value.auto,
}))
function setLanguage(lang) {
  language.value = lang
  msg.value = ''
  try {
    localStorage.setItem('mindlit-lang', lang)
  } catch {}
  try {
    const url = new URL(location.href)
    url.searchParams.set('lang', lang)
    history.replaceState(null, '', url)
  } catch {}
}
watch(
  language,
  (lang) => {
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en'
    document.title = 'MindLit · ' + ui.value.heading + ui.value.suffix
  },
  { immediate: true },
)
const counts = {}
papers.forEach((p) => p.tags.forEach((t) => (counts[t] = (counts[t] || 0) + 1)))
const tags = Object.keys(counts).sort((a, b) => counts[b] - counts[a])
const colors = ['jade', 'lilac', 'amber', 'blue', 'rose']
const tagColor = (t) => colors[tags.indexOf(t) % colors.length]
const date = Object.values(sync).sort().at(-1)
const defaults = { q: '', year: '', code: false, source: '', order: 'new' }
const f = reactive({ ...defaults, tags: [], bookmarks: false })
const saved = ref([])
const savedKey = 'mindlit-favorites'
const page = ref(1),
  perPage = 10
const open = ref(''),
  allTags = ref(false),
  mobile = ref(false),
  msg = ref(''),
  showTop = ref(false)
const listTop = ref(null),
  searchBox = ref(null),
  filterButton = ref(null)
const results = computed(() => queryPapers(index, f, saved.value))
const pages = computed(() => Math.ceil(results.value.length / perPage))
const visible = computed(() => results.value.slice((page.value - 1) * perPage, page.value * perPage))
const active = computed(() =>
  [...f.tags, f.year, sources.value[f.source], f.code ? ui.value.code : ''].filter(Boolean),
)
const pageNumbers = computed(() =>
  Array.from({ length: pages.value }, (_, i) => i + 1).filter(
    (n) => n === 1 || n === pages.value || Math.abs(n - page.value) < 2,
  ),
)
const params = () => new URLSearchParams(location.hash.slice(1))
function readState() {
  const u = params()
  Object.assign(f, defaults, {
    q: u.get('q') || '',
    year: years.includes(u.get('year')) ? u.get('year') : '',
    source: Object.hasOwn(sources.value, u.get('source')) ? u.get('source') : '',
    code: u.has('code'),
    order: ['old', 'title'].includes(u.get('order')) ? u.get('order') : 'new',
    bookmarks: u.has('saved'),
    tags: u.getAll('tag').filter((t) => tags.includes(t)),
  })
}
readState()
try {
  const local = JSON.parse(localStorage.getItem(savedKey) || '[]')
  if (Array.isArray(local)) saved.value = local.filter((title) => papers.some((p) => p.title === title))
} catch {}
watch(f, () => {
  page.value = 1
  open.value = ''
  const u = new URLSearchParams()
  Object.keys(defaults).forEach((k) => {
    if (f[k] !== defaults[k]) u.set(k, f[k])
  })
  f.tags.forEach((t) => u.append('tag', t))
  if (f.bookmarks) u.set('saved', '1')
  try {
    history.replaceState(null, '', location.href.split('#')[0] + (u.size ? '#' + u : ''))
  } catch {}
})
watch(pages, (n) => {
  if (page.value > n) page.value = Math.max(1, n)
})
watch(mobile, (on) => {
  document.body.style.overflow = on ? 'hidden' : ''
  nextTick(() =>
    on
      ? document.querySelector('.closeFilters')?.focus()
      : filterButton.value?.focus({ preventScroll: true }),
  )
})
let timer
function notice(message) {
  msg.value = message
  clearTimeout(timer)
  timer = setTimeout(() => (msg.value = ''), 2100)
}
function save(title) {
  const remove = saved.value.includes(title)
  saved.value = remove ? saved.value.filter((t) => t !== title) : [...saved.value, title]
  try {
    localStorage.setItem(savedKey, JSON.stringify(saved.value))
    notice(remove ? ui.value.removed : ui.value.added)
  } catch {
    notice(ui.value.localOnly)
  }
}
function reset() {
  Object.assign(f, defaults, { tags: [] })
  page.value = 1
}
function switchTab(b) {
  f.bookmarks = b
  reset()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function toggleTag(t) {
  f.tags = f.tags.includes(t) ? f.tags.filter((k) => k !== t) : [...f.tags, t]
}
function clear(t) {
  if (t === f.year) f.year = ''
  else if (t === sources.value[f.source]) f.source = ''
  else if (t === ui.value.code) f.code = false
  else toggleTag(t)
}
function go(n = 1) {
  page.value = n
  open.value = ''
  nextTick(() => listTop.value.scrollIntoView({ behavior: 'smooth', block: 'start' }))
}
function keys(e) {
  if (document.querySelector('dialog[open]')) return
  if (e.key === 'Escape') {
    mobile.value = false
    open.value = ''
  }
  if (e.key === '/' && !['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName) && !mobile.value) {
    e.preventDefault()
    searchBox.value.focus()
  }
}
function clearSearch() {
  f.q = ''
  searchBox.value.focus()
}
function applyFilters() {
  mobile.value = false
  go()
}
function filterByTag(t) {
  toggleTag(t)
  go()
}
function switchScroll() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function scroll() {
  showTop.value = window.scrollY > 670
}
const compact = ref(innerWidth < 480)
function resized() {
  compact.value = innerWidth < 480
  if (innerWidth > 800) mobile.value = false
}
const listeners = { keydown: keys, scroll, resize: resized, hashchange: readState }
onMounted(() => Object.entries(listeners).forEach(([e, fn]) => window.addEventListener(e, fn)))
onUnmounted(() => Object.entries(listeners).forEach(([e, fn]) => window.removeEventListener(e, fn)))
</script>

<template>
  <header :inert="mobile">
    <nav class="wrap">
      <button class="logo" :aria-label="ui.home" @click="switchTab(false)">
        <svg width="38" height="36" viewBox="0 0 40 37" aria-hidden="true">
          <path d="M20 34C8 34 1 27 1 12Q18 14 20 34" fill="#337e70" />
          <path d="M21 34Q21 16 39 12Q39 34 21 34" fill="#176057" />
          <path d="M20 24Q9 12 20 1Q31 12 20 24" fill="#72b097" />
          <path d="M3 4Q11 4 12 12Q4 12 3 4" fill="#eda86b" /></svg
        >MindLit
      </button>
      <div class="tabs">
        <button :class="{ sel: !f.bookmarks }" @click="switchTab(false)">
          <Library />{{ ui.library }}
        </button>
        <button :class="{ sel: f.bookmarks }" @click="switchTab(true)">
          <Bookmark />{{ ui.saved }} <small v-if="saved.length">{{ saved.length }}</small>
        </button>
      </div>
      <div class="out">
        <div class="language" role="group" aria-label="语言 / Language">
          <button lang="zh-CN" :aria-pressed="language === 'zh'" @click="setLanguage('zh')">中文</button>
          <button
            lang="en"
            aria-label="English"
            :aria-pressed="language === 'en'"
            @click="setLanguage('en')"
          >
            EN
          </button>
        </div>
        <a class="survey" href="https://arxiv.org/abs/2609.25186" target="_blank" rel="noopener"
          >{{ ui.survey }} <ArrowUpRight
        /></a>
        <Citations :language="language" />
        <a class="git" :href="repo" target="_blank" rel="noopener" :aria-label="ui.github">
          <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path
              d="M12 .5a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.23c-3.34.72-4.04-1.42-4.04-1.42-.55-1.39-1.34-1.76-1.34-1.76-1.09-.75.08-.73.08-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.84 2.81 1.31 3.5 1 .11-.78.42-1.31.76-1.61-2.66-.3-5.46-1.33-5.46-5.93 0-1.31.47-2.38 1.24-3.22-.12-.3-.54-1.53.12-3.18 0 0 1.01-.32 3.3 1.23a11.7 11.7 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.65.25 2.88.12 3.18a4.68 4.68 0 0 1 1.24 3.22c0 4.61-2.81 5.62-5.48 5.92.43.37.82 1.1.82 2.22v3.3c0 .32.22.7.83.58A12 12 0 0 0 12 .5"
            /></svg
          ><span>GitHub</span>
        </a>
      </div>
    </nav>
  </header>
  <main class="wrap">
    <section class="hero" :inert="mobile">
      <Garden />
      <div class="intro">
        <div class="kicker">
          <i /> AWESOME MENTAL HEALTH LLMS
        </div>
        <h1>
          {{ ui.heading }}<span>{{ ui.suffix }}</span>
        </h1>
        <div class="stats">
          <span><BookOpen />{{ papers.length }} {{ ui.papers }}</span
          ><i /> <span><Layers />{{ tags.length }} {{ ui.topics }}</span
          ><i />
          <span
            :title="
              Object.entries(sync)
                .map(([s, d]) => s + ' ' + d)
                .join(' · ')
            "
            ><span class="pulse" />{{ ui.updated }} {{ date }}</span
          >
        </div>
        <form @submit.prevent="go()" role="search">
          <Search /><input
            ref="searchBox"
            v-model="f.q"
            type="search"
            :aria-label="ui.searchLabel"
            :placeholder="compact ? ui.shortPlaceholder : ui.placeholder"
          />
          <button
            class="cross"
            v-if="f.q"
            type="button"
            :aria-label="ui.clearSearch"
            @click="clearSearch"
          >
            <X />
          </button>
          <kbd v-else>/</kbd>
          <button class="primary">{{ ui.search }}</button>
        </form>
      </div>
    </section>
    <div class="columns" ref="listTop">
      <div class="cover" v-if="mobile" @click="mobile = false" />
      <aside :class="{ drawer: mobile }" :aria-label="ui.filter">
        <div class="railHead">
          <SlidersHorizontal />{{ ui.filters }}
          <button @click="reset"><RotateCcw />{{ ui.reset }}</button>
          <button class="closeFilters" :aria-label="ui.closeFilters" @click="mobile = false">
            <X />
          </button>
        </div>
        <section>
          <h3>
            {{ ui.research }} <small>{{ ui.multiple }}</small>
          </h3>
          <label
            v-for="t in tags.slice(0, allTags ? tags.length : 8)"
            :key="t"
            :class="{ chosen: f.tags.includes(t) }"
          >
            <input type="checkbox" v-model="f.tags" :value="t" /><i class="dot" :class="tagColor(t)" />{{
              tagName(t)
            }}<small>{{ counts[t] }}</small>
          </label>
          <button class="more" @click="allTags = !allTags" :aria-expanded="allTags">
            {{ allTags ? ui.less : ui.more + ' (' + tags.length + ')'
            }}<ChevronDown :class="{ up: allTags }" />
          </button>
        </section>
        <section class="options">
          <h3>{{ ui.year }}</h3>
          <div class="select">
            <select v-model="f.year" :aria-label="ui.year">
              <option value="">{{ ui.years }}</option>
              <option v-for="y in years" :key="y">{{ y }}</option></select
            ><ChevronDown />
          </div>
          <h3>{{ ui.source }}</h3>
          <div class="select">
            <select v-model="f.source" :aria-label="ui.source">
              <option value="">{{ ui.allSources }}</option>
              <option v-for="(v, k) in sources" :key="k" :value="k">{{ v }}</option></select
            ><ChevronDown />
          </div>
          <label><input type="checkbox" v-model="f.code" />{{ ui.codeOnly }}</label>
        </section>
        <div class="apply">
          <button class="primary" @click="applyFilters">
            {{ ui.show }} {{ results.length }} {{ results.length === 1 && language === 'en' ? 'paper' : ui.papers }}
          </button>
        </div>
      </aside>
      <section class="results" :inert="mobile">
        <div class="bar">
          <h2>
            {{ f.bookmarks ? ui.saved : f.q || active.length ? ui.results : ui.all
            }}<small aria-live="polite">{{ results.length }}</small>
          </h2>
          <button ref="filterButton" class="filters" @click="mobile = true">
            <ListFilter />{{ ui.filter }}
          </button>
          <div class="select sort">
            <ArrowDownUp /><select :aria-label="ui.sort" v-model="f.order">
              <option value="new">{{ ui.newest }}</option>
              <option value="old">{{ ui.oldest }}</option>
              <option value="title">{{ ui.title }}</option></select
            ><ChevronDown />
          </div>
        </div>
        <div class="chips" v-if="active.length">
          <button v-for="t in active" :key="t" @click="clear(t)">{{ tagName(t) }}<X /></button>
          <button @click="reset">{{ ui.clear }}</button>
        </div>
        <article v-for="p in visible" :key="p.title">
          <div class="meta">
            <span class="venue" :title="p.venue">{{ p.venue }}</span>
            <span><CalendarDays />{{ p.date || ui.unknown }}</span>
            <span class="origin">{{
              p.source === 'README' ? ui.curated : ui.auto + ' · ' + p.source
            }}</span>
            <button
              class="save"
              :aria-label="saved.includes(p.title) ? ui.unsave : ui.save"
              :aria-pressed="saved.includes(p.title)"
              @click="save(p.title)"
            >
              <Bookmark />
            </button>
          </div>
          <h3 lang="en">
            <a :href="p.url" target="_blank" rel="noopener">{{ p.title }}</a>
          </h3>
          <p class="authors" v-if="p.authors.length" :title="p.authors.join(', ')">
            {{ p.authors.slice(0, 6).join(', ') }}{{ p.authors.length > 6 ? ' et al.' : '' }}
          </p>
          <div class="links">
            <div class="badges">
              <button v-for="t in p.tags" :key="t" :class="tagColor(t)" @click="filterByTag(t)">
                {{ tagName(t) }}
              </button>
            </div>
            <div class="actions">
              <button @click="open = open === p.title ? '' : p.title" :aria-expanded="open === p.title">
                {{ p.abstract ? ui.abstract : ui.details
                }}<ChevronDown :class="{ up: open === p.title }" />
              </button>
              <a v-for="l in p.links" :key="l.url" :href="l.url" target="_blank" rel="noopener">
                <CodeXml v-if="l.name.includes('Code')" /><Link2 v-else />{{ ui[l.name] || l.name }}</a
              >
              <a class="paper" :href="p.url" target="_blank" rel="noopener"
                ><FileText />{{ p.review ? ui.lookup : ui.original }}<ArrowUpRight
              /></a>
            </div>
          </div>
          <section class="abstract" v-if="open === p.title">
            <p v-if="p.review">{{ ui.review }}</p>
            <p v-if="p.abstract" lang="en">{{ p.abstract }}</p>
            <p v-if="p.authors.length > 6">{{ p.authors.join(', ') }}</p>
            <p v-for="r in p.resources" :key="r.name">
              <b>{{ r.name }}</b> · {{ r.desc }}
            </p>
            <p v-if="p.hints.length">{{ p.hints.join(' · ') }}</p>
            <a v-if="p.source === 'README'" :href="repo + '#readme'" target="_blank" rel="noopener"
              >{{ ui.info }} <ExternalLink
            /></a>
            <a v-else :href="p.url" target="_blank" rel="noopener"
              >{{ p.source }} {{ ui.auto }} · {{ ui.viewSource }} <ExternalLink
            /></a>
          </section>
        </article>
        <div class="empty" v-if="!visible.length">
          <SearchX />
          <h3>{{ f.bookmarks && !saved.length ? ui.emptySaved : ui.empty }}</h3>
          <p>
            {{ f.bookmarks && !saved.length ? ui.saveHint : ui.searchHint }}
          </p>
          <button class="primary" @click="f.bookmarks && !saved.length ? switchTab(false) : reset()">
            {{ f.bookmarks && !saved.length ? ui.browse : ui.resetFilters }}
          </button>
        </div>
        <div v-if="pages > 1" class="pages">
          <button :disabled="page === 1" :aria-label="ui.prev" @click="go(page - 1)">
            <ChevronLeft />
          </button>
          <template v-for="(n, i) in pageNumbers" :key="n">
            <span v-if="i && pageNumbers[i - 1] < n - 1">…</span>
            <button :aria-current="n === page ? 'page' : undefined" @click="go(n)">{{ n }}</button>
          </template>
          <button :disabled="page === pages" :aria-label="ui.next" @click="go(page + 1)">
            <ChevronRight />
          </button>
        </div>
      </section>
    </div>
  </main>
  <footer class="wrap" :inert="mobile">
    <p>
      MindLit · {{ ui.disclaimer }}<br />{{ ui.last }}　{{
        Object.entries(sync)
          .map(([s, d]) => s + ' ' + d)
          .join('　·　')
      }}
    </p>
    <a :href="repo + '/issues/new'" target="_blank" rel="noopener">{{ ui.feedback }} <ArrowUpRight /></a>
  </footer>
  <button v-show="showTop && !mobile" class="back" @click="switchScroll()" :aria-label="ui.top">
    <ArrowUp />
  </button>
  <div role="status" class="toast" v-if="msg"><Check />{{ msg }}</div>
</template>
