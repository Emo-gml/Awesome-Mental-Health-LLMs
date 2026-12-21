<script setup>
import { computed, ref, reactive, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  LayoutList,
  Rows3,
  BookOpenText,
  FolderOpen,
  CalendarRange,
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
import artwork from './cover.svg'
import Citations from './Citations.vue'
import SubmitPaper from './SubmitPaper.vue'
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
const colors = ['blue', 'lilac', 'jade', 'amber', 'rose']
const dense = ref(false)
try {
  dense.value = localStorage.getItem('mindlit-density') === 'dense'
} catch {}
function setDense(value) {
  dense.value = value
  try {
    localStorage.setItem('mindlit-density', value ? 'dense' : 'standard')
  } catch {}
}
const topicOrder = [
  '心理咨询',
  '情感支持',
  '评测与基准',
  '智能体',
  '临床评估',
  '安全与伦理',
  '多模态',
  '数据集',
]
const ordered = [
  ...topicOrder.filter((t) => tags.includes(t)),
  ...tags.filter((t) => !topicOrder.includes(t)),
]
const isZh = computed(() => language.value === 'zh')
const displayAuthors = (p) => p.authors.slice(0, 5).join(', ') + (p.authors.length > 5 ? ', et al.' : '')
const sourcesCount = Object.fromEntries(
  ['README', 'arXiv', 'PubMed'].map((s) => [s, papers.filter((p) => p.source === s).length]),
)
const activeYear = years.slice(0, 3)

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
  if (mobile.value && e.key === 'Tab') {
    const controls = document.querySelectorAll('aside button:not([disabled]),aside select,aside input')
    const first = controls[0],
      last = controls[controls.length - 1]
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first.focus()
    }
  }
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
const useShortLabel = () => innerWidth < 480 || (innerWidth > 660 && innerWidth < 1080)
const compact = ref(useShortLabel())
function resized() {
  compact.value = useShortLabel()
  if (innerWidth > 860) mobile.value = false
}
const listeners = { keydown: keys, scroll, resize: resized, hashchange: readState }
onMounted(() => Object.entries(listeners).forEach(([e, fn]) => window.addEventListener(e, fn)))
onUnmounted(() => Object.entries(listeners).forEach(([e, fn]) => window.removeEventListener(e, fn)))
</script>

<template>
  <header :inert="mobile">
    <nav class="wrap">
      <button class="logo" :aria-label="ui.home" @click="switchTab(false)">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256" aria-hidden="true">
 <defs>
  <linearGradient id="ba" x1="0" y1=".2" x2=".8" y2="1"><stop stop-color="#46caae"/><stop offset=".65" stop-color="#159e9c"/><stop offset="1" stop-color="#137b8b"/></linearGradient>
  <linearGradient id="bb" x1=".74" y1="0" x2=".2" y2="1"><stop stop-color="#367cba"/><stop offset="1" stop-color="#0a495f"/></linearGradient>
 </defs>
 <path d="M26 4C12.3 4 2 13.6 2 26.1C2 32.5 4.7 37.5 10.2 42.1L7.2 52.4Q6.7 54.5 9.2 53.4L21 47.6C22.5 47.9 24.4 48 26 48C40 48 49.8 38.3 49.8 26.1C49.8 13.6 39.2 4 26 4Z" fill="url(#ba)"/>
 <path fill="url(#bb)" d="M52.4 19.4C65.8 28 64.6 43.3 54.8 51L56.7 58.6Q57.2 60.8 54.9 59.7L44.7 55.1C37.9 56.5 31.6 55.3 26.4 51.6C45 51 56 36.6 52.4 19.4Z"/>
 <g stroke="#fff" stroke-width="4.2" stroke-linecap="round"><path d="M13.6 25v4M21.4 17.3v18.3M29.2 22.3v9.6M37 24.6v3.9"/></g>
 <circle cx="37" cy="16.7" r="3.4" fill="#ffda8d"/>
</svg><span>Mind<span class="lit">Lit</span></span>
      </button>
      <div class="tabs">
        <button :class="{ sel: !f.bookmarks }" @click="switchTab(false)">
          <BookOpenText />{{ ui.library }}
        </button>
        <button :class="{ sel: f.bookmarks }" @click="switchTab(true)">
          <Bookmark />{{ ui.saved }} <small v-if="saved.length">{{ saved.length }}</small>
        </button>
      </div>
      <div class="out">
        <a class="survey" href="https://arxiv.org/abs/2609.25186" target="_blank" rel="noopener">
          {{ ui.survey }} <ArrowUpRight />
        </a>
        <Citations :language="language" />
        <i class="navRule"></i>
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
      <img class="coverArt" :src="artwork" alt="" aria-hidden="true"/>
      <div class="intro">
        <div class="kicker"><i /> AWESOME MENTAL HEALTH LLMS</div>
        <h1>
          {{ ui.heading }}<span>{{ ui.suffix }}</span>
        </h1>
        <div class="stats">
          <span
            ><BookOpen /> <strong>{{ papers.length }}</strong> {{ ui.papers }}</span
          ><i />
          <span
            ><Layers /> <strong>{{ tags.length }}</strong> {{ ui.topics }}</span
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
      <aside
        :role="mobile ? 'dialog' : undefined"
        :aria-modal="mobile || undefined"
        :class="{ drawer: mobile }"
        :aria-label="ui.filter"
      >
        <div class="railHead">
          <SlidersHorizontal />{{ ui.filters }}
          <button @click="reset"><RotateCcw />{{ ui.reset }}</button>
          <button class="closeFilters" :aria-label="ui.closeFilters" @click="mobile = false">
            <X />
          </button>
        </div>
        <section class="dates">
          <h3><CalendarRange />{{ ui.year }}</h3>
          <div class="yearLine">
            <button
              v-for="y in activeYear"
              :key="y"
              @click="f.year = f.year === y ? '' : y"
              :aria-pressed="f.year === y"
            >
              {{ y }}
            </button>
            <div class="select yearPicker" :class="{ chosen: f.year && !activeYear.includes(f.year) }">
              <span>{{ f.year && !activeYear.includes(f.year) ? f.year : isZh ? '更多' : 'More' }}</span>
              <select v-model="f.year" :aria-label="ui.year">
                <option value="">{{ ui.years }}</option>
                <option v-for="y in years" :key="y">{{ y }}</option></select
              ><ChevronDown />
            </div>
          </div>
        </section>
        <section class="subjects">
          <h3>
            <Layers />{{ ui.research }} <small>{{ ui.multiple }}</small>
          </h3>
          <label
            v-for="t in ordered.slice(0, allTags ? tags.length : 8)"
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
          <h3><FolderOpen />{{ ui.source }}</h3>
          <div class="select">
            <select v-model="f.source" :aria-label="ui.source">
              <option value="">{{ ui.allSources }}</option>
              <option v-for="(v, k) in sources" :key="k" :value="k">
                {{ v }} ({{ sourcesCount[k] }})
              </option></select
            ><ChevronDown />
          </div>
          <label><input type="checkbox" v-model="f.code" />{{ ui.codeOnly }}</label>
        </section>
        <div class="apply">
          <button class="primary" @click="applyFilters">
            {{ ui.show }} {{ results.length }}
            {{ results.length === 1 && language === 'en' ? 'paper' : ui.papers }}
          </button>
        </div>
      </aside>
      <section class="results" :class="{ dense }" :inert="mobile">
        <div class="bar">
          <h2>
            {{ f.bookmarks ? ui.saved : f.q || active.length ? ui.results : ui.all
            }}<small aria-live="polite">{{ results.length }}</small>
          </h2>
          <SubmitPaper :repo="repo" :language="language" />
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
          <div class="density" role="group" :aria-label="isZh ? '列表视图' : 'List view'">
            <button
              :aria-label="isZh ? '标准视图' : 'Standard view'"
              :title="isZh ? '标准视图' : 'Standard view'"
              :aria-pressed="!dense"
              @click="setDense(false)"
            >
              <LayoutList />
            </button>
            <button
              :aria-label="isZh ? '紧凑视图' : 'Compact view'"
              :title="isZh ? '紧凑视图' : 'Compact view'"
              :aria-pressed="dense"
              @click="setDense(true)"
            >
              <Rows3 />
            </button>
          </div>
        </div>
        <div class="chips" v-if="active.length">
          <button v-for="t in active" :key="t" @click="clear(t)">{{ tagName(t) }}<X /></button>
          <button @click="reset">{{ ui.clear }}</button>
        </div>
        <div v-if="visible.length" class="paperList">
          <article v-for="p in visible" :key="p.title" :class="{ expanded: open === p.title }">
            <div class="meta">
              <span
                class="venue"
                :class="p.venue.toLowerCase() === 'arxiv' ? 'arxiv' : p.source.toLowerCase()"
                :title="p.venue"
                >{{ p.venue }}</span
              >
              <span><CalendarDays />{{ p.date || ui.unknown }}</span>
              <span class="origin"
                ><i /><span class="longSource">{{
                  p.source === 'README' ? ui.curated : ui.auto + ' · ' + p.source
                }}</span
                ><span class="shortSource">{{
                  p.source === 'README' ? ui.curated : p.source === p.venue ? ui.auto : p.source
                }}</span></span
              >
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
              {{ displayAuthors(p) }}
            </p>
            <div class="links">
              <div class="badges">
                <button
                  v-for="t in p.tags"
                  :key="t"
                  :class="tagColor(t)"
                  :aria-pressed="f.tags.includes(t)"
                  @click="filterByTag(t)"
                >
                  {{ tagName(t) }}
                </button>
              </div>
              <div class="actions">
                <button
                  @click="open = open === p.title ? '' : p.title"
                  :aria-expanded="open === p.title"
                >
                  {{ p.abstract ? ui.abstract : ui.details
                  }}<ChevronDown :class="{ up: open === p.title }" />
                </button>
                <a v-for="l in p.links" :key="l.url" :href="l.url" target="_blank" rel="noopener">
                  <CodeXml v-if="l.name.includes('Code')" /><Link2 v-else />{{ ui[l.name] || l.name }}</a
                >
                <a class="paper" :href="p.url" target="_blank" rel="noopener"
                  >{{ p.review ? ui.lookup : ui.original }}<ArrowUpRight
                /></a>
              </div>
            </div>
            <section class="abstract" v-if="open === p.title">
              <p v-if="p.review">{{ ui.review }}</p>
              <h4 v-if="p.abstract">{{ ui.abstract }}</h4>
              <p v-if="p.abstract" lang="en">{{ p.abstract }}</p>
              <p v-if="p.authors.length">
                <b>{{ isZh ? '作者' : 'Authors' }}</b> · {{ p.authors.join(', ') }}
              </p>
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
        </div>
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
    <a class="mobileRepo" :href="repo" target="_blank" rel="noopener">GitHub <ArrowUpRight /></a>
    <a :href="repo + '/issues/new'" target="_blank" rel="noopener">{{ isZh ? '反馈问题' : 'Send feedback' }} <ArrowUpRight /></a>
  </footer>
  <button v-show="showTop && !mobile" class="back" @click="switchScroll()" :aria-label="ui.top">
    <ArrowUp />
  </button>
  <div role="status" class="toast" v-if="msg"><Check />{{ msg }}</div>
</template>
