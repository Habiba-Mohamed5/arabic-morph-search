// The same four tokenizers as morph.py and the same BM25 as index.py, in the
// browser, over 8,316 held-out verses. No server: the page fetches the verses
// once and builds four indexes in memory.

const WORD = /[\u0621-\u064A\u0660-\u0669A-Za-z0-9_]+/g;
const MARKS = /[\u064B-\u0652\u0670\u0640]/g;
const PREFIXES = ["وال","بال","كال","فال","ولل","لل","ال","و","ف","ب","ك","ل"];
const SUFFIXES = ["هما","كما","هم","هن","كم","كن","ها","نا","ون","ين","ات","ان","ه","ي"];
const FOLD = { "أ":"ا", "إ":"ا", "آ":"ا", "ى":"ي", "ة":"ه" };
const MIN_STEM = 3;
const LEVELS = [
  { level: 0, name: "exact", blurb: "letters only" },
  { level: 1, name: "folded", blurb: "+ أ/ا · ة/ه" },
  { level: 2, name: "prefixes", blurb: "+ و ب ك ل ال" },
  { level: 3, name: "suffixes", blurb: "+ ها هم نا ون ات" },
];

function words(text) { return (text.replace(MARKS, "").match(WORD)) || []; }
function fold(word) { return [...word].map(ch => FOLD[ch] || ch).join(""); }

let lexicon = new Set();
let documents = [];
let indexes = [];

function stem(word, level) {
  let key = level >= 1 ? fold(word) : word;
  if (level >= 2) {
    for (const prefix of PREFIXES) {
      if (key.startsWith(prefix) && key.length - prefix.length >= MIN_STEM) {
        const rest = key.slice(prefix.length);
        if (lexicon.has(rest)) { key = rest; break; }
      }
    }
  }
  if (level >= 3) {
    for (const suffix of SUFFIXES) {
      if (key.endsWith(suffix) && key.length - suffix.length >= MIN_STEM) {
        const rest = key.slice(0, -suffix.length);
        if (lexicon.has(rest)) { key = rest; break; }
      }
    }
  }
  return key;
}

function tokens(text, level) { return words(text).map(w => stem(w, level)); }

function build(level) {
  const postings = new Map();
  const lengths = [];
  for (let d = 0; d < documents.length; d++) {
    const terms = tokens(documents[d], level);
    lengths.push(terms.length);
    const counts = new Map();
    for (const term of terms) counts.set(term, (counts.get(term) || 0) + 1);
    for (const [term, tf] of counts) {
      if (!postings.has(term)) postings.set(term, []);
      postings.get(term).push([d, tf]);
    }
  }
  const average = lengths.reduce((a, b) => a + b, 0) / (lengths.length || 1);
  return { level, postings, lengths, average, total: documents.length };
}

function search(idx, query, limit = 5) {
  const terms = [...new Set(tokens(query, idx.level))];
  if (!terms.length) return { count: 0, results: [] };
  const k1 = 1.5, b = 0.75;
  const scores = new Map();
  for (const term of terms) {
    const list = idx.postings.get(term) || [];
    const idf = Math.log(1 + (idx.total - list.length + 0.5) / (list.length + 0.5));
    for (const [d, tf] of list) {
      const norm = 1 - b + b * idx.lengths[d] / (idx.average || 1);
      scores.set(d, (scores.get(d) || 0) + idf * tf * (k1 + 1) / (tf + k1 * norm));
    }
  }
  const ranked = [...scores.entries()].sort((a, b) => b[1] - a[1]);
  return { count: ranked.length, results: ranked.slice(0, limit).map(([d]) => d) };
}

function highlight(text, query) {
  const clean = query.replace(MARKS, "");
  if (!clean) return text;
  const marks = [clean];
  const stripped = stem(clean, 2);
  if (stripped && stripped !== clean) marks.push(stripped);
  let out = text;
  for (const mark of marks) {
    out = out.split(mark).join("<mark>" + mark + "</mark>");
  }
  return out;
}

function render(query) {
  const host = document.getElementById("levels");
  host.textContent = "";
  for (let i = 0; i < LEVELS.length; i++) {
    const meta = LEVELS[i];
    const { count, results } = search(indexes[i], query);
    const card = document.createElement("div");
    card.className = "level";
    const title = document.createElement("h3");
    title.textContent = meta.name;
    const countLine = document.createElement("div");
    countLine.className = "count";
    countLine.textContent = String(count);
    const unit = document.createElement("small");
    unit.textContent = " verses";
    countLine.appendChild(unit);
    const blurb = document.createElement("div");
    blurb.className = "small";
    blurb.textContent = meta.blurb;
    const list = document.createElement("ol");
    for (const doc of results) {
      const item = document.createElement("li");
      item.innerHTML = highlight(documents[doc], query);
      list.appendChild(item);
    }
    card.append(title, countLine, blurb, list);
    host.appendChild(card);
  }
}

async function start() {
  const response = await fetch("verses.json");
  documents = await response.json();
  const counts = new Map();
  for (const text of documents) for (const w of words(text)) {
    const key = fold(w);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  lexicon = new Set([...counts.entries()].filter(([, n]) => n >= 2).map(([w]) => w));
  indexes = LEVELS.map(meta => build(meta.level));
  const box = document.getElementById("q");
  const status = document.getElementById("status");
  if (status) status.textContent = documents.length + " verses, four indexes ready";
  box.disabled = false;
  box.addEventListener("input", () => render(box.value));
  for (const button of document.querySelectorAll(".example")) {
    button.addEventListener("click", () => { box.value = button.dataset.q; render(box.value); });
  }
  render("");
}

start();
