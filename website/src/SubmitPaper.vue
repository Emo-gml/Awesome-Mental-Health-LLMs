<script setup>
import { computed, reactive, ref } from 'vue'
import { FilePlus2, ArrowUpRight, X, Info } from 'lucide-vue-next'
import { topics } from './i18n.js'
import { papers } from './library.json'

const props = defineProps({ language: String, repo: String })
const zh = computed(() => props.language === 'zh')
const dialog = ref(null)
const opened = ref(false)
const error = ref('')
const fields = reactive({
  Title: '',
  URL: '',
  Year: '',
  Venue: '',
  Topic: '',
  Authors: '',
  Code: '',
  Relevance: '',
})
const year = new Date().getFullYear()
const cleanTitle = (s) =>
  s
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]/gu, '')
function paperUrl(value) {
  const s = value.trim()
  if (/^10\.\d{4,9}\/\S+$/i.test(s)) return 'https://doi.org/' + s
  const arxiv = s.match(
    /^(?:arxiv:\s*|https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf|html)\/)?(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?\/?$/i,
  )
  return arxiv ? 'https://arxiv.org/abs/' + arxiv[1] : s
}
const urlKey = (s) =>
  paperUrl(s)
    .toLowerCase()
    .replace(/\/$/, '')
    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '')
const duplicate = computed(() => {
  const t = cleanTitle(fields.Title),
    u = urlKey(fields.URL)
  return papers.find((p) => (t && cleanTitle(p.title) === t) || (u && urlKey(p.url) === u))
})
const heading = computed(() => (zh.value ? '提交论文' : 'Submit a paper'))
const optional = computed(() => (zh.value ? '选填' : 'optional'))
const draft = computed(() => {
  const data = { ...fields, URL: paperUrl(fields.URL) }
  const body = [
    '### MindLit paper',
    ...Object.entries(data).map(([k, v]) => k + ': ' + String(v).trim().replace(/[\r\n\u2028\u2029]+/g, ' ')),
  ].join('\n')
  const title = '[Paper] ' + fields.Title.trim().slice(0, 160)
  return props.repo + '/issues/new?' + new URLSearchParams({ title, body })
})
function edited() {
  opened.value = false
  error.value = ''
}
function show() {
  error.value = ''
  opened.value = false
  dialog.value.showModal()
  dialog.value.scrollTop = 0
}
function validLink(value) {
  try {
    const url = new URL(value)
    return (
      /^https:\/\/[a-z0-9.-]+\.[a-z]{2,}\//i.test(value) &&
      !url.username &&
      !url.password &&
      url.pathname !== '/' &&
      !/[\s\\<>]/.test(value)
    )
  } catch {
    return false
  }
}
function submit() {
  error.value = ''
  if (duplicate.value) return
  if (
    !cleanTitle(fields.Title) ||
    !fields.Venue.trim() ||
    !/^20\d\d$/.test(String(fields.Year)) ||
    Number(fields.Year) > year
  ) {
    error.value = zh.value ? '请核对论文标题、年份和发表渠道。' : 'Check the title, year and venue.'
  } else if (
    !validLink(paperUrl(fields.URL)) ||
    (fields.Code.trim() && !validLink(fields.Code.trim()))
  ) {
    error.value = zh.value
      ? '请填写有效的 HTTPS 原文及代码链接，也可直接输入 DOI 或 arXiv 编号。'
      : 'Use HTTPS links. A DOI or arXiv ID is also accepted for the paper.'
  } else if (draft.value.length > 6800) {
    error.value = zh.value
      ? '内容较长，请缩短作者或研究说明。'
      : 'Please shorten the author list or relevance note.'
  } else {
    window.open(draft.value, '_blank', 'noopener,noreferrer')
    opened.value = true
  }
}
</script>
<template>
  <button class="submitPaper" aria-haspopup="dialog" @click="show"><FilePlus2 />{{ heading }}</button>
  <Teleport to="body">
    <dialog ref="dialog" class="suggest" aria-labelledby="submit-title" @click.self="dialog.close()">
      <div class="inner">
        <div class="head">
          <h2 id="submit-title"><FilePlus2 />{{ heading }}</h2>
          <button :aria-label="zh ? '关闭' : 'Close'" @click="dialog.close()"><X /></button>
        </div>
        <p class="disclosure">
          <Info /><span>{{
            zh
              ? '仅提交已公开的研究。下一步需要登录 GitHub 并创建公开 Issue，审核通过后才会收录。请勿填写联系方式、病例或咨询记录。'
              : 'Submit published work or public preprints. Sign in to GitHub and create a public issue in the next step. Submissions require review. Do not include contact details, case histories or counseling records.'
          }}</span>
        </p>
        <form
          @submit.prevent="submit"
          @input="edited"
          autocomplete="off"
        >
          <label
            >{{ zh ? '论文标题' : 'Paper title'
            }}<input
              v-model="fields.Title"
              required
              maxlength="300"
              :placeholder="zh ? '完整原文标题' : 'Full original title'"
          /></label>
          <label
            >{{ zh ? '论文链接、DOI 或 arXiv 编号' : 'Paper URL, DOI or arXiv ID'
            }}<input v-model="fields.URL" required maxlength="380" placeholder="https://arxiv.org/abs/…"
          /></label>
          <p class="warning" role="status" v-if="duplicate">
            {{ zh ? '已收录，无需重复提交。' : 'Already in the library.' }}
            <a :href="duplicate.url" target="_blank" rel="noopener"
              >{{ duplicate.title }} <ArrowUpRight
            /></a>
          </p>
          <div class="pair">
            <label
              >{{ zh ? '发表年份' : 'Year'
              }}<input
                v-model="fields.Year"
                type="number"
                required
                min="2000"
                :max="year"
                :placeholder="String(year)"
            /></label>
            <label
              >{{ zh ? '期刊、会议或预印本平台' : 'Journal, conference or preprint server'
              }}<input v-model="fields.Venue" required maxlength="100" placeholder="ACL, arXiv, JMIR…"
            /></label>
          </div>
          <label
            >{{ zh ? '研究主题' : 'Topic' }}
            <select v-model="fields.Topic" required>
              <option value="" disabled>{{ zh ? '请选择最相关的主题' : 'Select a topic' }}</option>
              <option v-for="(en, cn) in topics" :value="en" :key="cn">{{ zh ? cn : en }}</option>
            </select>
          </label>
          <label
            >{{ zh ? '作者' : 'Authors' }} <small>{{ optional }}</small><input
              v-model="fields.Authors"
              maxlength="350"
              :placeholder="zh ? '多位作者请用分号隔开' : 'Separate authors with semicolons'"
          /></label>
          <label
            >{{ zh ? '代码或项目链接' : 'Code or project URL' }} <small>{{ optional }}</small><input
              v-model="fields.Code"
              maxlength="260"
              placeholder="https://github.com/…"
          /></label>
          <label
            >{{ zh ? '与心理健康大模型的关联' : 'Relevance to mental health LLMs' }}
            <small>{{ optional }}</small><input
              v-model="fields.Relevance"
              maxlength="240"
              :placeholder="zh ? '一句话说明，供审核参考' : 'Brief note for reviewers'"
          /></label>
          <p v-if="error" class="warning" role="alert">{{ error }}</p>
          <p v-if="opened" class="step" role="status">
            {{
              zh
                ? '请在 GitHub 页面点击「Create」完成提交。若新页面未打开，'
                : 'Click Create on GitHub to finish. If the page did not open, '
            }}<a :href="draft" target="_blank" rel="noopener noreferrer">{{
              zh ? '点此继续' : 'continue here'
            }}</a>
          </p>
          <div class="bottom">
            <a
              :href="repo + '/issues?q=is%3Aissue+is%3Aopen+label%3Apaper-pending'"
              target="_blank"
              rel="noopener"
              >{{ zh ? '待审核列表' : 'Review queue' }} <ArrowUpRight
            /></a>
            <button class="primary" :disabled="!!duplicate">
              {{ zh ? '前往 GitHub 确认' : 'Continue to GitHub' }} <ArrowUpRight />
            </button>
          </div>
        </form>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
.submitPaper {
  color: white;
  background: linear-gradient(115deg, #078477, #08677e);
  padding: 0 21px;
  min-height: 44px;
  gap: 9px;
  margin-right: 5px;
  font-size: 16px;
  font-weight: 650;
  border-radius: 11px;
  white-space: nowrap;
  box-shadow: 0 3px 9px #076d7429, inset 0 0 0 1px #00636421;
}
.submitPaper svg {
  width: 20px;
  height: 20px;
  stroke-width: 2.1;
}
.submitPaper:hover {
  color: white;
  background: #075d69;
  box-shadow: 0 4px 12px #065a6333;
}
.submitPaper:focus-visible {
  outline: 3px solid #075d69;
  outline-offset: 3px;
}
.submitPaper:active {
  box-shadow: inset 0 2px 4px #073f4b45;
}
.suggest {
  width: min(94vw, 590px);
  max-height: 90vh;
  max-height: 90dvh;
  overscroll-behavior: contain;
  padding: 0;
  border: 0;
  border-radius: 18px;
  box-shadow: 0 20px 80px #0e343637;
  color: var(--ink);
}
.suggest::backdrop {
  background: #0c303a66;
  backdrop-filter: blur(3px);
}
.inner {
  padding: 0 24px;
}
.head,
.bottom {
  display: flex;
  gap: 10px;
  align-items: center;
  justify-content: space-between;
  position: sticky;
  background: white;
  z-index: 1;
}
.head {
  top: 0;
  padding: 19px 0 13px;
}
.head h2 svg {
  color: var(--brand);
  width: 22px;
  height: 22px;
}
.head button {
  height: 32px;
  width: 32px;
  border-radius: 50%;
  background: #eff5f4;
}
.disclosure,
.step,
.warning {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  background: #edf7f5;
  color: #285e5d;
  font-size: 13px;
  line-height: 1.55;
  padding: 12px;
  border-radius: 10px;
  overflow-wrap: anywhere;
}
.disclosure svg {
  margin-top: 2px;
}
.suggest form {
  display: grid;
  width: 100%;
  gap: 13px;
  box-shadow: none;
  background: transparent;
  border: 0;
  border-radius: 0;
  padding: 0;
  margin: 15px 0 0;
}
.pair {
  display: grid;
  grid-template-columns: 26% 1fr;
  gap: 13px;
  align-items: end;
}
label {
  font-size: 13px;
  font-weight: 600;
  min-width: 0;
}
small {
  font-size: 12px;
  font-weight: 400;
  color: var(--dim);
  margin-left: 4px;
}
input,
select {
  margin-top: 5px;
  display: block;
  width: 100%;
  font-size: 14px;
  font-weight: 400;
  line-height: 1.4;
  border: 1px solid #d4e2e1;
  background: #fff;
  height: 38px;
  border-radius: 8px;
  padding: 7px 10px;
  outline: none;
}
select {
  appearance: auto;
}
input:focus,
select:focus {
  box-shadow: 0 0 0 3px #117b8015;
  border-color: #46a39e;
}
input::placeholder {
  font-size: 14px;
}
.bottom {
  bottom: 0;
  border-top: 1px solid var(--line);
  padding: 12px 0 16px;
}
.bottom button {
  padding: 0 16px;
  font-size: 14px;
}
.suggest a {
  font-weight: 600;
  font-size: 13px;
  color: var(--brand);
  display: inline;
}
.suggest a:hover {
  text-decoration: underline;
}
.suggest a svg {
  width: 14px;
  height: 14px;
  vertical-align: middle;
}
.warning,
.step {
  display: block;
}
.warning {
  background: #fff4e2;
  color: #804b14;
}
@media (min-width: 861px) and (max-width: 980px) {
  .submitPaper {
    margin-right: 0;
    padding: 0 13px;
    font-size: 14px;
    gap: 6px;
  }
  :global(.results .bar) {
    gap: 8px;
  }
  :global(.results .bar h2) {
    white-space: nowrap;
    font-size: 18px;
  }
  :global(.results .bar .sort select) {
    padding-left: 12px;
    padding-right: 29px;
  }
  :global(.results .bar .sort svg:first-child) {
    display: none;
  }
}
@media (max-width: 730px) {
  :global(.results .bar) {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto auto;
    gap: 10px;
  }
  :global(.results .bar h2) {
    grid-column: 1/3;
  }
  .submitPaper {
    grid-column: 3 / -1;
    justify-self: end;
    margin-right: 0;
    padding: 0 15px;
    font-size: 15px;
    gap: 7px;
  }
  :global(.bar .filters) {
    justify-self: start;
    padding: 5px 10px;
    border: 1px solid var(--line);
    background: white;
    border-radius: 8px;
    height: 34px;
  }
  :global(.results .bar .sort) {
    grid-column: 2 / 4;
    justify-self: end;
  }
  :global(.bar .density) {
    justify-self: end;
  }
  .inner {
    padding: 0 15px;
  }
  .head {
    padding: 12px 0;
  }
  .suggest form {
    gap: 10px;
  }
  input,
  select {
    font-size: 16px;
    height: 41px;
  }
  .bottom button {
    padding: 0 12px;
    font-size: 13px;
  }
  .bottom a {
    font-size: 12px;
  }
  .bottom {
    padding-bottom: max(12px, env(safe-area-inset-bottom));
  }
}
</style>
