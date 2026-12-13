"use strict";
const T = {
  en: {
    title: "Bangladesh food price outlook", item: "Item", place: "Division", market: "Price type", period: "Chart period",
    retail: "Retail", wholesale: "Wholesale", m6: "Last 6 months", all: "All weeks", other: "বাংলা",
    asof: d => `Market prices for the week ending ${d}`,
    stale: n => `These prices are ${n} days old. The market may have moved since.`,
    loadError: "The price data could not be loaded. Check your connection and reload the page.",
    fallback: (p, n) => `Too few markets in ${p} report this price (fewer than ${n}). Showing the whole country instead.`,
    fallbackType: "This item has no price of the type you chose. Showing the other price type.",
    latest: (t, p) => `Latest ${t.toLowerCase()} price, ${p}`, per: { kg: "taka per kg", litre: "taka per litre", piece: "taka each", leaf: "taka per leaf" },
    markets: n => `Typical price across ${n} markets. A single shop can be higher or lower.`,
    outlook: "Where the price is likely to be", outlookNote: "Ranges built to contain the price 8 times out of 10.",
    weeks: n => n === 1 ? "In 1 week" : `In ${n} weeks`, around: d => `around ${d}`, wide: "Too uncertain to plan with", weak: "Less reliable: often missed",
    trackOwn: (a, n) => `Held ${a} of ${n} times in past tests`, trackGroup: p => `Held ${p} of the time for similar items`,
    chart: "Price so far, and the likely range", chartNote: "Line: typical weekly price. Shaded: likely range.",
    table: "Show as a table", week: "Week ending", price: "Typical price (taka)", range: "Likely range", now: "latest",
    compare: "Price by division", compareNote: "Latest price, cheapest first. Choose a division to see its outlook. Quality and variety can differ between places.",
    about: "How to read this",
    aboutList: (a, b) => [
      "Prices are collected by the Department of Agricultural Marketing (DAM). This is an independent project, not a DAM service.",
      "The range starts from the latest price and shows how far prices like this one have usually moved. It does not predict whether the price will go up or down: no model we tested could do that clearly better than the latest price.",
      `“Past tests” are forecasts made as if it were each week from ${a} to ${b}, then compared with what really happened.`,
      "The line shows the middle price of the markets that reported that week. It can also shift when different markets report, not only when prices change.",
      "The data starts in June 2025, so yearly seasons, Ramadan and Eid are not built in yet. Expect bigger moves around them.",
    ],
    national: "All Bangladesh",
  },
  bn: {
    title: "বাংলাদেশের খাদ্যপণ্যের দামের পূর্বাভাস", item: "পণ্য", place: "বিভাগ", market: "দামের ধরন", period: "চার্টের সময়",
    retail: "খুচরা", wholesale: "পাইকারি", m6: "গত ৬ মাস", all: "সব সপ্তাহ", other: "English",
    asof: d => `${d} তারিখে শেষ হওয়া সপ্তাহের বাজারদর`,
    stale: n => `এই দাম ${n} দিন আগের। এর মধ্যে বাজারদর বদলে থাকতে পারে।`,
    loadError: "দামের তথ্য আনা যায়নি। ইন্টারনেট সংযোগ দেখে পাতাটি আবার খুলুন।",
    fallback: (p, n) => `${p} বিভাগে খুব কম বাজার এই দাম জানিয়েছে (${n}টির কম)। তাই সারা দেশের দাম দেখানো হচ্ছে।`,
    fallbackType: "এই পণ্যের জন্য আপনার বাছাই করা ধরনের দাম নেই। অন্য ধরনের দাম দেখানো হচ্ছে।",
    latest: (t, p) => `সর্বশেষ ${t} দাম, ${p}`, per: { kg: "টাকা প্রতি কেজি", litre: "টাকা প্রতি লিটার", piece: "টাকা প্রতিটি", leaf: "টাকা প্রতি পাতা" },
    markets: n => `${n}টি বাজারের সাধারণ দাম। কোনো দোকানে দাম কম বা বেশি হতে পারে।`,
    outlook: "দাম কোথায় থাকতে পারে", outlookNote: "১০ বারের মধ্যে ৮ বার দাম এই সীমার মধ্যে থাকবে, এভাবে হিসাব করা।",
    weeks: n => `${num(n)} সপ্তাহ পরে`, around: d => `${d} নাগাদ`, wide: "খুব অনিশ্চিত, এর ওপর ভরসা করে পরিকল্পনা করবেন না", weak: "কম নির্ভরযোগ্য: আগে অনেকবার মেলেনি",
    trackOwn: (a, n) => `আগের পরীক্ষায় ${n} বারের মধ্যে ${a} বার মিলেছে`, trackGroup: p => `একই ধরনের পণ্যে ${p} বার মিলেছে`,
    chart: "এ পর্যন্ত দাম ও সম্ভাব্য সীমা", chartNote: "রেখা: সপ্তাহের সাধারণ দাম। রঙিন অংশ: সম্ভাব্য সীমা।",
    table: "টেবিল আকারে দেখুন", week: "সপ্তাহ শেষ", price: "সাধারণ দাম (টাকা)", range: "সম্ভাব্য সীমা", now: "সর্বশেষ",
    compare: "বিভাগ অনুযায়ী দাম", compareNote: "সর্বশেষ দাম, কম থেকে বেশি। কোনো বিভাগ বাছাই করলে তার পূর্বাভাস দেখা যাবে। জায়গাভেদে মান ও জাত আলাদা হতে পারে।",
    about: "কীভাবে পড়বেন",
    aboutList: (a, b) => [
      "দাম সংগ্রহ করে কৃষি বিপণন অধিদপ্তর (DAM)। এটি একটি স্বাধীন প্রকল্প, অধিদপ্তরের সেবা নয়।",
      "সীমাটি সর্বশেষ দাম থেকে শুরু হয় এবং এ ধরনের দাম সাধারণত কতটা ওঠানামা করে তা দেখায়। দাম বাড়বে না কমবে, তা এটি বলে না: আমাদের পরীক্ষায় কোনো মডেলই সর্বশেষ দামের চেয়ে স্পষ্টভাবে ভালো করেনি।",
      `“আগের পরীক্ষা” মানে ${a} থেকে ${b} পর্যন্ত প্রতি সপ্তাহে করা পূর্বাভাস, যা পরে আসল দামের সঙ্গে মেলানো হয়েছে।`,
      "রেখাটি ওই সপ্তাহে দাম জানানো বাজারগুলোর মাঝামাঝি দাম দেখায়। দাম না বদলালেও, ভিন্ন বাজার দাম জানালে রেখা কিছুটা সরতে পারে।",
      "তথ্য শুরু জুন ২০২৫ থেকে। তাই মৌসুম, রমজান ও ঈদের প্রভাব এখনো হিসাবে নেই। ওই সময়ে দাম বেশি বদলাতে পারে।",
    ],
    national: "সারা দেশ",
  },
};
const BN = {
  Dhaka: "ঢাকা", Chattogram: "চট্টগ্রাম", Khulna: "খুলনা", Rajshahi: "রাজশাহী", Rangpur: "রংপুর", Sylhet: "সিলেট", Barishal: "বরিশাল", Mymensingh: "ময়মনসিংহ",
  Vegetable: "সবজি", Spices: "মসলা", Foodgrains: "খাদ্যশস্য", Dal: "ডাল", Fish: "মাছ", Fruit: "ফল", Poultry: "মুরগি", Oil: "তেল", Egg: "ডিম", Meat: "মাংস", Milk: "দুধ",
  Others: "অন্যান্য", Fertilizer: "সার", "Oil Seed": "তেলবীজ", "Betel Nut/Betel Leaf": "পান ও সুপারি",
};
const GROUP_ORDER = ["Vegetable", "Spices", "Foodgrains", "Dal", "Egg", "Fish", "Poultry", "Meat", "Oil", "Fruit", "Milk"];
const POPULAR = ["831-kg", "945-kg", "837-kg", "612-kg", "797-kg", "682-piece", "818-litre", "676-kg"];

const $ = id => document.getElementById(id);
const cache = new Map();
let meta, lang, state, item, request = 0;

const locale = () => lang === "bn" ? "bn-BD" : "en-GB";
const num = (x, o) => new Intl.NumberFormat(locale(), o).format(x);
let fine = false;  // one decimal for cheap items, and where whole taka would hide a narrow range
const taka = x => num(x, fine || x < 20 ? { minimumFractionDigits: 1, maximumFractionDigits: 1 } : { maximumFractionDigits: 0 });
const span = a => taka(a.lo) === taka(a.hi) ? taka(a.lo) : `${taka(a.lo)}–${taka(a.hi)}`;
const addWeeks = (iso, n) => { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 7 * n); return d; };
const day = (d, year) => new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short", ...(year && { year: "numeric" }), timeZone: "UTC" }).format(d);
const place = p => p === meta.national ? T[lang].national : lang === "bn" ? BN[p] || p : p;
const group = g => g === "কলাই" ? (lang === "bn" ? g : "Pulses (kolai)") : lang === "bn" ? BN[g] || g : g;

function el(tag, props = {}, ...kids) {  // text is always inserted as text, never as HTML
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in n ? n[k] = v : n.setAttribute(k, v);
  n.append(...kids);
  return n;
}
function svg(tag, attrs, text) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== undefined) n.textContent = text;
  return n;
}

function readHash() {
  const [key, type, division] = decodeURIComponent(location.hash.slice(1)).split("/");
  return {
    key: meta.items.some(i => i.key === key) ? key : meta.items.some(i => i.key === POPULAR[0]) ? POPULAR[0] : meta.items[0].key,
    type: type === "wholesale" ? type : "retail",
    division: division === meta.national || division in BN ? division : "Dhaka",
    period: state?.period || "m6",
  };
}

function fillControls() {
  const t = T[lang];
  document.documentElement.lang = lang;
  document.title = t.title;
  document.querySelectorAll("[data-t]").forEach(n => { n.textContent = t[n.dataset.t]; });
  $("lang").textContent = t.other;
  $("lang").lang = lang === "bn" ? "en" : "bn";
  $("asof").textContent = t.asof(day(addWeeks(meta.week, 0), true));
  const age = Math.floor((Date.now() - addWeeks(meta.week, 0)) / 864e5);
  $("stale").hidden = age <= 14;
  $("stale").textContent = t.stale(num(age));
  const options = (id, pairs, value) => { $(id).replaceChildren(...pairs.map(([v, s]) => el("option", { value: v }, s))); $(id).value = value; };
  const rank = g => (GROUP_ORDER.indexOf(g) + 1) || 99;
  const groups = [...new Set(meta.items.map(i => i.group))].sort((a, b) => rank(a) - rank(b));
  $("item").replaceChildren(...groups.map(g => el("optgroup", { label: group(g) },
    ...meta.items.filter(i => i.group === g).map(i => el("option", { value: i.key }, label(i))))));
  $("item").value = state.key;
  options("place", [meta.national, ...Object.keys(BN).slice(0, 8)].map(p => [p, place(p)]), state.division);
  options("type", ["retail", "wholesale"].map(x => [x, t[x]]), state.type);
  options("period", ["m6", "all"].map(x => [x, t[x]]), state.period);
  $("popular").replaceChildren(...POPULAR.map(k => meta.items.find(i => i.key === k)).filter(Boolean).map(i =>
    el("button", { type: "button", "aria-pressed": i.key === state.key, onclick: () => go({ key: i.key }) }, label(i))));
  $("aboutList").replaceChildren(...t.aboutList(day(addWeeks(meta.track_from, 0), true), day(addWeeks(meta.track_to, 0), true)).map(s => el("li", {}, s)));
}
function label(i) {
  const twin = meta.items.some(o => o !== i && o.en === i.en);  // same item sold per kg and per piece
  return (lang === "bn" ? i.bn : i.en) + (twin ? ` (${T[lang].per[i.unit]})` : "");
}

function pickSeries() {  // the asked-for series, or the closest one that exists, and why
  const s = item.series, find = (t, d) => s[`${t}|${d}`] && { type: t, division: d, data: s[`${t}|${d}`] };
  const other = state.type === "retail" ? "wholesale" : "retail";
  return find(state.type, state.division) || find(state.type, meta.national) || find(other, state.division) || find(other, meta.national)
    || (([t, d]) => find(t, d))(Object.keys(s)[0].split("|"));
}

async function go(change) {
  state = { ...state, ...change };
  history.replaceState(null, "", "#" + encodeURIComponent(`${state.key}/${state.type}/${state.division}`));
  await load();
}
async function load() {
  fillControls();
  const id = ++request, key = state.key;
  try {
    if (!cache.has(key)) cache.set(key, await getJSON(`data/items/${key}.json`));
  } catch (e) { if (id === request) fail(); return; }
  if (id !== request) return;  // a newer choice was made while this one was loading
  item = cache.get(key);
  $("error").hidden = true;
  $("content").hidden = false;
  render();
}
async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
function fail() { $("content").hidden = true; $("error").hidden = false; $("error").textContent = T[lang].loadError; }

function render() {
  const t = T[lang], shown = pickSeries(), s = shown.data, info = meta.items.find(i => i.key === state.key);
  const near = s.ahead[meta.horizons[0]], notes = [];
  fine = s.latest < 100 && near.hi - near.lo < 3;
  if (shown.division !== state.division) notes.push(t.fallback(place(state.division), num(meta.min_markets)));
  if (shown.type !== state.type) notes.push(t.fallbackType);
  $("fallback").hidden = !notes.length;
  $("fallback").textContent = notes.join(" ");
  $("heroLabel").textContent = `${label(info)} · ${t.latest(t[shown.type], place(shown.division))}`;
  $("hero").textContent = taka(s.latest);
  $("heroUnit").textContent = t.per[info.unit];
  $("heroNote").textContent = t.markets(num(s.markets));
  $("tiles").replaceChildren(...meta.horizons.map(h => {
    const a = s.ahead[h], [hit, n] = a.track || [];
    const weak = a.track && hit / n < .65;
    const track = !a.track ? "" : a.own ? t.trackOwn(num(hit), num(n)) : t.trackGroup(num(hit / n, { style: "percent", maximumFractionDigits: 0 }));
    return el("div", { className: a.wide ? "tile wide" : "tile" },
      el("span", { className: "muted" }, `${t.weeks(h)}, ${t.around(day(addWeeks(meta.week, h)))}`), el("b", {}, span(a)),
      ...(a.wide ? [el("p", { className: "flag" }, t.wide)] : []),
      ...(weak ? [el("p", { className: "flag" }, t.weak)] : []), el("p", { className: "muted" }, track));
  }));
  drawChart(s);
  drawTable(s);
  drawBars(shown);
}

function niceTicks(lo, hi, n) {
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].find(m => m * p >= raw) * p;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return { ticks: out, digits: step < 1 ? (step < .1 ? 2 : 1) : step % 1 ? 1 : 0 };
}

function drawChart(s) {
  const t = T[lang], box = $("chart"), W = Math.max(box.clientWidth, 280), H = 280, m = { l: 44, r: 16, t: 20, b: 28 };
  const n = meta.weeks.length, first = state.period === "m6" ? Math.max(0, n - 26) : 0, last = n - 1, end = last + Math.max(...meta.horizons);
  const past = s.history.map((v, i) => ({ i, v })).slice(first).filter(p => p.v !== null);
  const ahead = [{ i: last, lo: s.latest, hi: s.latest }, ...meta.horizons.map(h => ({ i: last + h, ...s.ahead[h] }))];
  let lo = Math.min(...past.map(p => p.v), ...ahead.map(a => a.lo)), hi = Math.max(...past.map(p => p.v), ...ahead.map(a => a.hi));
  const least = .15 * s.latest;  // do not blow up a 1% wiggle to the full height
  if (hi - lo < least) { const c = (hi + lo) / 2; lo = c - least / 2; hi = c + least / 2; }
  const pad = (hi - lo) * .06; lo = Math.max(0, lo - pad); hi += pad;
  const x = i => m.l + (i - first) / (end - first) * (W - m.l - m.r), y = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
  const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", tabindex: 0, "aria-label": `${t.chart}. ${$("heroLabel").textContent}: ${taka(s.latest)}` });
  const { ticks, digits } = niceTicks(lo, hi, 4);
  for (const v of ticks) {
    g.append(svg("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: "var(--grid)" }),
      svg("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, num(v, { minimumFractionDigits: digits, maximumFractionDigits: digits })));
  }
  const months = []; // one label per month start, thinned to what fits
  for (let i = first; i <= end; i++) { const d = addWeeks(meta.weeks[0], i); if (d.getUTCDate() <= 7) months.push([i, d]); }
  const every = Math.ceil(months.length / Math.floor((W - m.l) / 64));
  months.forEach(([i, d], k) => { if (k % every === 0 && x(i) < W - 24) g.append(svg("text", { x: x(i), y: H - 8, "text-anchor": "middle" }, new Intl.DateTimeFormat(locale(), { month: "short", ...((d.getUTCMonth() === 0 || k === 0) && W > 500 && { year: "2-digit" }), timeZone: "UTC" }).format(d))); });
  g.append(svg("path", { fill: "var(--series)", "fill-opacity": .18, d: "M" + [...ahead.map(a => [a.i, a.hi]), ...ahead.slice().reverse().map(a => [a.i, a.lo])].map(([i, v]) => `${x(i)},${y(v)}`).join("L") + "Z" }));
  let d = "", prev = -9;
  for (const p of past) { d += `${p.i === prev + 1 ? "L" : "M"}${x(p.i)},${y(p.v)}`; prev = p.i; }
  g.append(svg("path", { d, fill: "none", stroke: "var(--series)", "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
  g.append(svg("circle", { cx: x(last), cy: y(s.latest), r: 5, fill: "var(--series)", stroke: "var(--surface)", "stroke-width": 2 }),
    svg("text", { x: x(last), y: y(s.latest) - 12, "text-anchor": "middle", class: "strong" }, taka(s.latest)));
  const hair = svg("line", { y1: m.t, y2: H - m.b, stroke: "var(--axis)", visibility: "hidden" });
  g.append(hair);
  box.replaceChildren(g);

  const stops = [...past.filter(p => p.i < last), ...ahead.map((a, k) => k ? a : { i: last, v: s.latest })];
  let at = stops.findIndex(p => p.i === last);
  const show = k => {
    at = k; const p = stops[k], r = g.getBoundingClientRect();
    hair.setAttribute("x1", x(p.i)); hair.setAttribute("x2", x(p.i)); hair.setAttribute("visibility", "visible");
    $("tip").replaceChildren(el("b", {}, p.v !== undefined ? taka(p.v) : span(p)),
      `${day(addWeeks(meta.weeks[0], p.i), true)} · ${p.v === undefined ? t.range : p.i === last ? t.now : t.price}`);
    $("tip").hidden = false;
    const w = $("tip").offsetWidth, left = r.left + x(p.i) * r.width / W;
    $("tip").style.left = `${Math.min(Math.max(8, left + (left > innerWidth / 2 ? -w - 12 : 12)), innerWidth - w - 8)}px`;
    $("tip").style.top = `${Math.max(8, r.top + 8)}px`;
  };
  const hide = () => { $("tip").hidden = true; hair.setAttribute("visibility", "hidden"); };
  const nearest = e => { const r = g.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width; return stops.reduce((b, p, k) => Math.abs(x(p.i) - px) < Math.abs(x(stops[b].i) - px) ? k : b, 0); };
  g.onpointermove = g.onpointerdown = e => show(nearest(e));
  g.onpointerleave = g.onblur = hide;
  g.onfocus = () => { if (g.matches(":focus-visible")) show(at); };
  g.onkeydown = e => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); show(Math.min(Math.max(at + k, 0), stops.length - 1)); } };
}

function drawTable(s) {
  const t = T[lang], row = (a, b, tag = "td") => el("tr", {}, el(tag, {}, a), el(tag, {}, b));
  const from = state.period === "m6" ? Math.max(0, meta.weeks.length - 26) : 0;
  $("table").replaceChildren(el("table", {}, el("thead", {}, row(t.week, t.price, "th")), el("tbody", {},
    ...meta.horizons.slice().reverse().map(h => row(day(addWeeks(meta.week, h), true), `${t.range}: ${span(s.ahead[h])}`)),
    row(`${day(addWeeks(meta.week, 0), true)} (${t.now})`, taka(s.latest)),
    ...s.history.map((v, i) => [v, i]).slice(from).reverse().filter(([v]) => v !== null).map(([v, i]) => row(day(addWeeks(meta.weeks[0], i), true), taka(v))))));
}

function drawBars(shown) {
  const rows = Object.entries(item.series).map(([k, d]) => [...k.split("|"), d])
    .filter(([type]) => type === shown.type).sort((a, b) => a[2].latest - b[2].latest);
  const max = Math.max(...rows.map(r => r[2].latest));
  $("bars").replaceChildren(...rows.map(([, p, d]) => el("button", { type: "button", className: "bar", "aria-pressed": p === shown.division, onclick: () => go({ division: p, type: shown.type }) },
    el("span", {}, place(p)), el("span", { className: "track" }, el("i", { style: `width:${d.latest / max * 78}%` }), el("span", {}, taka(d.latest))))));
}

async function start() {
  lang = localStorage.getItem("lang") || (navigator.language.startsWith("bn") ? "bn" : "en");
  try { meta = await getJSON("data/index.json"); } catch (e) { fail(); return; }
  state = readHash();
  $("item").onchange = e => go({ key: e.target.value });
  $("place").onchange = e => go({ division: e.target.value });
  $("type").onchange = e => go({ type: e.target.value });
  $("period").onchange = e => go({ period: e.target.value });
  $("lang").onclick = () => { lang = lang === "bn" ? "en" : "bn"; localStorage.setItem("lang", lang); load(); };
  addEventListener("hashchange", () => { state = readHash(); load(); });
  let width = innerWidth;
  addEventListener("resize", () => { if (item && innerWidth !== width) { width = innerWidth; drawChart(pickSeries().data); } });
  addEventListener("scroll", () => { $("tip").hidden = true; }, { passive: true });
  await load();
}
start();
