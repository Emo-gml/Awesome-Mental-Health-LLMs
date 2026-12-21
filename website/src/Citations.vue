<script setup>
import { ref, computed } from 'vue'
import { Copy, Check, Quote, ArrowUpRight, X } from 'lucide-vue-next'
import { surveyBib } from './library.json'

const props = defineProps({ language: { type: String, required: true } })
const zh = computed(() => props.language === 'zh')
const title = computed(() => (zh.value ? '引用此项调查' : 'Cite this survey'))
const dialog = ref(null)
const citation = ref(null)
const copied = ref(false)
const manual = ref(false)
function show() {
  copied.value = manual.value = false
  dialog.value.showModal()
  dialog.value.scrollTop = 0
}
async function copy() {
  copied.value = manual.value = false
  try {
    await navigator.clipboard.writeText(surveyBib)
    copied.value = true
  } catch {
    const range = document.createRange()
    range.selectNodeContents(citation.value)
    const selection = window.getSelection()
    selection.removeAllRanges()
    selection.addRange(range)
    manual.value = true
  }
}
</script>

<template>
  <button class="cite" aria-haspopup="dialog" :aria-label="title" :title="title" @click="show">
    <Quote /><span>{{ title }}</span
    ><b>{{ zh ? '引用' : 'Cite' }}</b>
  </button>
  <Teleport to="body">
    <dialog ref="dialog" aria-labelledby="citation-title" @click.self="dialog.close()">
      <div class="citation-content">
        <div class="head">
          <h2 id="citation-title"><Quote />{{ title }}</h2>
          <button class="close" autofocus :aria-label="zh ? '关闭' : 'Close'" @click="dialog.close()">
            <X />
          </button>
        </div>
        <section>
          <div class="row">
            <a href="https://arxiv.org/abs/2609.25186" target="_blank" rel="noopener">
              {{ zh ? '阅读综述原文' : 'Read the survey' }} <ArrowUpRight />
            </a>
            <button class="copy" @click="copy">
              <Check v-if="copied" /><Copy v-else />
              <span aria-live="polite">{{
                copied ? (zh ? '已复制' : 'Copied') : zh ? '复制 BibTeX' : 'Copy BibTeX'
              }}</span>
            </button>
          </div>
          <pre id="bib-survey" ref="citation" lang="en">{{ surveyBib }}</pre>
          <p role="status" v-if="manual">
            {{
              zh
                ? '已选中引用，请使用系统复制功能。'
                : 'Citation selected. Use your device’s Copy command.'
            }}
          </p>
        </section>
      </div>
    </dialog>
  </Teleport>
</template>
<style scoped>
.cite,
.copy {
  background: #176c5d;
  color: white;
  padding: 9px 14px;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}
.cite:hover,
.copy:hover {
  background: #115448;
  color: white;
}
.cite b {
  display: none;
}
dialog {
  color: var(--ink);
  padding: 0;
  border: none;
  border-radius: 18px;
  width: min(750px, 94vw);
  max-height: 90vh;
  max-height: 90dvh;
  box-shadow: 0 24px 80px #132e3140;
  overscroll-behavior: contain;
}
dialog::backdrop {
  background: #102e3166;
  backdrop-filter: blur(3px);
}
:global(body:has(dialog[open])) {
  overflow: hidden;
}
.citation-content {
  padding: 0 24px 24px;
}
.head,
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.head {
  position: sticky;
  top: 0;
  background: white;
  padding: 18px 0 12px;
  border-bottom: 1px solid var(--line);
}
.head h2 svg {
  color: var(--teal);
  width: 22px;
  height: 22px;
}
.close {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #f3f6f5;
}
section {
  margin-top: 18px;
}
a {
  font-size: 15px;
  font-weight: 620;
  line-height: 1.35;
  text-align: left;
}
a:hover {
  text-decoration: underline;
}
.copy {
  font-size: 12px;
  padding: 8px 11px;
}
.copy svg {
  width: 14px;
  height: 14px;
}
pre {
  margin: 10px 0 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  background: #f4f8f6;
  color: #243d3c;
  border: 1px solid #e1ebe6;
  padding: 13px 16px;
  border-radius: 10px;
  font:
    12px/1.55 ui-monospace,
    Menlo,
    monospace;
}
p {
  font-size: 13px;
  margin-top: 8px;
}
@media (max-width: 1100px) {
  .cite {
    padding: 8px 11px;
  }
  .cite span {
    display: none;
  }
  .cite b {
    display: inline;
    font-weight: 600;
  }
}
@media (max-width: 620px) {
  .citation-content {
    padding: 0 15px 16px;
  }
  .head {
    padding: 12px 0;
  }
  .head h2 {
    font-size: 18px;
  }
  .row {
    gap: 8px;
  }
  a {
    font-size: 14px;
  }
  pre {
    font-size: 11px;
    padding: 10px;
  }
  .copy {
    padding: 8px;
  }
  .cite {
    padding: 7px 9px;
    font-size: 12px;
  }
  .cite svg {
    display: none;
  }
}
@media (max-width: 460px) {
  :global(.out .git) {
    display: none;
  }
}
@media (max-width: 375px) {
  .cite {
    padding: 7px;
  }
  .cite b {
    display: none;
  }
  .cite svg {
    display: block;
    width: 15px;
    height: 15px;
  }
}
</style>
