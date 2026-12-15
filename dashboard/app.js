"use strict";
const GROUP_ORDER = ["Vegetable", "Spices", "Foodgrains", "Dal", "Egg", "Fish", "Poultry", "Meat", "Oil", "Fruit", "Milk"];
const DIVISIONS = Object.keys(BN).slice(0, 8);
const CALL = 4;  // weeks the model predicts; beyond that the "prediction" is today's price, drawn as a hollow dot
const WEEK = 7 * 864e5, FLAT = .01;  // moves under 1% are called "about the same"
const $ = id => document.getElementById(id);
const cache = new Map();
let meta, lang, state, item, request = 0;

// ------------------------------------------------------------------ text helpers
const t = () => T[lang];
const num = (x, o) => new Intl.NumberFormat(lang === "bn" ? "bn-BD" : "en-GB", o).format(x);
const taka = x => num(x, x < 100 ? { minimumFractionDigits: 1, maximumFractionDigits: 1 } : { maximumFractionDigits: 0 });
const pct = (x, signed) => num(x, { style: "percent", maximumFractionDigits: Math.abs(x) < .0995 && !signed ? 1 : 0, ...(signed && { signDisplay: "exceptZero" }) });
const span = a => taka(a.lo) === taka(a.hi) ? taka(a.lo) : `${taka(a.lo)}–${taka(a.hi)}`;
const ms = iso => Date.parse((iso.length === 7 ? iso + "-15" : iso) + "T00:00:00Z");
const when = (time, o) => new Intl.DateTimeFormat(lang === "bn" ? "bn-BD" : "en-GB", { ...o, timeZone: "UTC" }).format(time);
const day = time => when(time, { day: "numeric", month: "short" });
const month = time => when(time, { month: "long", year: "numeric" });
const place = p => p === meta.national ? t().national : lang === "bn" ? BN[p] || p : p;
const group = g => g === "কলাই" ? (lang === "bn" ? g : "Pulses (kolai)") : lang === "bn" ? BN[g] || g : g;
const weeks = h => t().weeks(lang === "bn" ? num(h) : h);
const info = key => meta.items.find(i => i.key === key);
function label(i) {
  const twin = meta.items.some(o => o !== i && o.en === i.en);  // the same item sold per kg and per piece
  return (lang === "bn" ? i.bn : i.en) + (twin ? ` (${t().per[i.unit]})` : "");
}
function el(tag, props = {}, ...kids) {  // text always goes in as text, never as HTML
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
function segment(id, options, value, change) {  // [value, label, disabled]
  const focused = $(id).contains(document.activeElement) ? document.activeElement.dataset.v : null;
  $(id).replaceChildren(...options.map(([v, s, off]) => {
    const b = el("button", { type: "button", "aria-pressed": v === value, disabled: !!off, onclick: () => go(change(v)) }, s);
    b.dataset.v = v;
    return b;
  }));
  if (focused !== null) [...$(id).children].find(b => b.dataset.v === focused)?.focus();
}

// ------------------------------------------------------------------ state
function readHash() {
  const [key, type, division, source] = decodeURIComponent(location.hash.slice(1)).split("/");
  const first = Object.keys(SHORT).find(info);
  return {
    period: "m6", h: 1, sc: "war", oil: 50, ...state,
    key: info(key) ? key : first || meta.items[0].key, type: type === "wholesale" ? type : "retail",
    division: division === meta.national || DIVISIONS.includes(division) ? division : "Dhaka",
    source: ["tcb", "wfp"].includes(source) ? source : "dam",
  };
}
async function go(change) {
  const before = state.key;
  state = { ...state, ...change };
  history.replaceState(null, "", "#" + encodeURIComponent([state.key, state.type, state.division, state.source].join("/")));
  if (item && before === state.key) render(); else await load();
}
async function load() {
  drawStall();
  const id = ++request, key = state.key;
  try {
    if (!cache.has(key)) cache.set(key, await getJSON(`data/items/${key}.json`));
  } catch (e) { if (id === request) fail(); return; }
  if (id !== request) return;  // a newer choice was made while this one was loading
  item = cache.get(key);
  $("error").hidden = true;
  for (const s of ["content", "whatif", "more"]) $(s).hidden = false;
  render();
}
async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
function fail() {
  for (const s of ["content", "whatif", "more"]) $(s).hidden = true;
  $("error").hidden = false;
  $("error").textContent = t().loadError;
}

/** The price series to show: the one asked for, or the closest that exists, with the reasons in `notes`. */
function pick() {
  const notes = [], last = ms(meta.week);
  if (state.source === "tcb" && item.tcb) {
    const times = meta.tcb.weeks.map(ms), start = times.at(-1);
    if (state.division !== "Dhaka" || state.type !== "retail") notes.push(t().onlyDhaka);
    return { source: "tcb", notes, start, times, history: item.tcb.history, latest: item.tcb.latest, ahead: item.tcb.ahead, where: t().whereTcb(day(start)) };
  }
  if (state.source === "wfp" && item.wfp) {
    const places = item.wfp.places, division = places[state.division] ? state.division : places[meta.national] ? meta.national : Object.keys(places)[0];
    const times = item.wfp.months.map(ms), start = times.at(-1);
    if (division !== state.division) notes.push(t().onlyRetail(place(state.division)));
    return { source: "wfp", notes, start, times, history: places[division], latest: places[division].at(-1), ahead: null, where: t().whereWfp(place(division), month(start)) };
  }
  if (state.source !== "dam") notes.push(t().noSource(state.source.toUpperCase()));
  const s = item.series, get = (ty, d) => s[`${ty}|${d}`] && { type: ty, division: d, ...s[`${ty}|${d}`] };
  const other = state.type === "retail" ? "wholesale" : "retail";
  const got = get(state.type, state.division) || get(state.type, meta.national) || get(other, state.division) || get(other, meta.national) || get(...Object.keys(s)[0].split("|"));
  if (got.division !== state.division) notes.push(t().fallback(place(state.division), num(meta.min_markets)));
  if (got.type !== state.type) notes.push(t().fallbackType);
  return { source: "dam", notes, start: last, times: meta.weeks.map(ms), ...got, where: t().whereDam(t()[got.type], place(got.division), num(got.markets), day(last)) };
}

// ------------------------------------------------------------------ drawing
function drawStall() {
  document.documentElement.lang = lang;
  document.title = t().tab;
  document.querySelectorAll("[data-t]").forEach(n => { n.textContent = t()[n.dataset.t]; });
  $("lang").textContent = t().other;
  $("lang").lang = lang === "bn" ? "en" : "bn";
  const age = Math.floor((Date.now() - ms(meta.week)) / 864e5);
  $("stale").hidden = age <= 14;
  $("stale").textContent = t().stale(num(age));
  const crates = Object.keys(SHORT).map(info).filter(Boolean).map(i =>
    el("button", { type: "button", "aria-pressed": i.key === state.key, onclick: () => go({ key: i.key }) }, art(i.en, i.group), SHORT[i.key][lang === "bn" ? 1 : 0]));
  $("popular").replaceChildren(...crates, el("button", { type: "button", className: "all", onclick: openPicker }, t().all(num(meta.items.length))));
  $("aboutList").replaceChildren(...t().aboutList.map(([h, p]) => el("div", {}, el("h3", {}, h), el("p", {}, p))));
}

function openPicker() {
  $("search").value = "";
  $("search").placeholder = t().search;
  $("search").setAttribute("aria-label", t().search);
  drawList();
  $("picker").showModal();
}
function drawList() {
  const q = $("search").value.trim().toLowerCase(), rank = g => (GROUP_ORDER.indexOf(g) + 1) || 99;
  const hits = meta.items.filter(i => `${i.en} ${i.bn} ${(SHORT[i.key] || []).join(" ")} ${group(i.group)}`.toLowerCase().includes(q));
  const groups = [...new Set(hits.map(i => i.group))].sort((a, b) => rank(a) - rank(b));
  $("list").replaceChildren(...(groups.length ? groups.flatMap(g => [el("h3", {}, art("", g), group(g)),
    el("div", {}, ...hits.filter(i => i.group === g).map(i =>
      el("button", { type: "button", "aria-current": i.key === state.key, onclick: () => { $("picker").close(); go({ key: i.key }); } }, label(i))))]) : [el("p", {}, t().none)]));
}

function render() {
  const s = pick(), i = info(state.key), h = state.h;
  $("art").replaceChildren(art(i.en, i.group));
  $("name").textContent = label(i);
  $("where").textContent = s.where;
  $("place").replaceChildren(...[meta.national, ...DIVISIONS].map(p => el("option", { value: p }, place(p))));
  $("place").value = state.division;
  segment("type", ["retail", "wholesale"].map(x => [x, t()[x], s.source !== "dam" && x === "wholesale"]), s.type || "retail", v => ({ type: v }));
  segment("source", [["dam", "DAM"], ["tcb", "TCB", !item.tcb], ["wfp", "WFP", !item.wfp]], s.source, v => ({ source: v }));
  $("fallback").hidden = !s.notes.length;
  $("fallback").textContent = s.notes.join(" ");

  segment("horizon", meta.horizons.map(x => [String(x), weeks(x)]), String(h), v => ({ h: +v }));
  $("horizon").setAttribute("aria-label", t().horizon);
  $("horizon").hidden = $("meter").hidden = !s.ahead;
  document.querySelector(".arrow").style.display = document.querySelector(".next").style.display = s.ahead ? "" : "none";
  $("todayLabel").textContent = s.source === "wfp" ? t().lastKnown(month(s.start)) : t().today;
  $("today").textContent = taka(s.latest);
  $("unit").textContent = t().per[i.unit];
  if (s.ahead) {
    const a = s.ahead[h], move = a.p / s.latest - 1;
    $("nextLabel").textContent = t().next(day(s.start + h * WEEK));
    $("next").textContent = taka(a.p);
    $("verdict").textContent = Math.abs(move) < FLAT ? t().same : t()[move > 0 ? "up" : "down"](pct(Math.abs(move)));
    meter($("meter"), a, s.latest, [a, { lo: s.latest, hi: s.latest }], t().likely);
  }
  trust(s, h);
  segment("period", ["m6", "y1", "full"].map(x => [x, t()[x]]), state.period, v => ({ period: v }));
  drawChart(s);
  drawTable(s);
  drawWhatIf(s);
  drawBars(s);
}

function trust(s, h) {
  const parts = [];
  if (s.source === "wfp") parts.push(t().wfpCall(month(s.start)));
  else if (s.source === "tcb") {
    if (s.ahead[h].wide) parts.push(el("strong", {}, t().wide), " ");
    const [hit, n] = meta.tcb.track[h];
    parts.push(t().tcbCall(pct(Math.round(hit / n * 100) / 100, false)));
  } else {
    const a = s.ahead[h], [hit, n] = a.track || [];
    if (a.wide) parts.push(el("strong", {}, t().wide), " ");
    if (a.track && hit / n < .65) parts.push(el("strong", {}, t().weak), " ");
    if (a.track) parts.push((a.own ? t().trackOwn(num(hit), num(n)) : t().trackGroup(num(hit / n, { style: "percent", maximumFractionDigits: 0 }))) + t().miss(pct(a.miss)));
    if (h === 8) parts.push(" " + t().noCall);
  }
  $("trust").replaceChildren(...parts);
}

/** A range bar: band = likely range, dot = prediction, tick = today. `frame` lists every range sharing the scale. */
function meter(box, a, today, frame, caption) {
  const lo = Math.min(...frame.map(f => f.lo)), hi = Math.max(...frame.map(f => f.hi)), pad = Math.max((hi - lo) * .16, today * .01);
  const x = v => Math.min(Math.max((v - lo + pad) / (hi - lo + 2 * pad) * 100, 0), 100);
  const at = (cls, v, text = "") => el("span", { className: cls, style: `left:${x(v)}%` }, text);
  const ends = taka(a.lo) === taka(a.hi) ? [at("end", (a.lo + a.hi) / 2, taka(a.lo))]
    : x(a.hi) - x(a.lo) < 16 ? [at("end", (a.lo + a.hi) / 2, span(a))] : [at("end", a.lo, taka(a.lo)), at("end", a.hi, taka(a.hi))];
  box.replaceChildren(el("div", { className: "band", style: `left:${x(a.lo)}%;width:${Math.max(x(a.hi) - x(a.lo), 1)}%` }),
    el("div", { className: "tick", style: `left:${x(today)}%` }), el("div", { className: "dot", style: `left:${x(a.p)}%` }),
    at("cap", (a.lo + a.hi) / 2, caption), ...ends);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `${caption}: ${span(a)}. ${t().predicted}: ${taka(a.p)}. ${t().now}: ${taka(today)}`);
}

function niceTicks(lo, hi, n) {
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].find(m => m * p >= raw) * p, out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return { ticks: out, digits: step < 1 ? (step < .1 ? 2 : 1) : step % 1 ? 1 : 0 };
}
const since = s => state.period === "full" ? -Infinity : s.start - (state.period === "m6" ? 26 : 52) * WEEK;

function drawChart(s) {
  const box = $("chart"), W = Math.max(box.clientWidth, 280), H = W < 500 ? 280 : 340, m = { l: 46, r: 18, t: 26, b: 30 };
  $("legend").replaceChildren(...[["", "legendPast"], ["p", "legendNext"], ["r", "legendRange"]].slice(0, s.ahead ? 3 : 1).map(([c, k]) => el("span", {}, el("i", { className: c }), t()[k])));
  const all = s.times.map((x, k) => ({ x, v: s.history[k], k })).filter(p => p.v !== null && p.x >= since(s));
  const past = [...all.filter(p => p.x < s.start), { x: s.start, v: s.latest, k: s.times.length - 1 }];
  const ahead = s.ahead ? [{ x: s.start, p: s.latest, lo: s.latest, hi: s.latest }, ...meta.horizons.map(h => ({ x: s.start + h * WEEK, ...s.ahead[h] }))] : [];
  let lo = Math.min(...past.map(p => p.v), ...ahead.map(a => a.lo)), hi = Math.max(...past.map(p => p.v), ...ahead.map(a => a.hi));
  const least = .15 * s.latest;  // do not blow up a 1% wiggle to the full height
  if (hi - lo < least) { const c = (hi + lo) / 2; lo = c - least / 2; hi = c + least / 2; }
  const pad = (hi - lo) * .07; lo = Math.max(0, lo - pad); hi += pad;
  const x0 = past[0].x, x1 = ahead.length ? ahead.at(-1).x : Math.max(s.start, x0 + WEEK);
  const x = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), y = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
  const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", tabindex: 0, "aria-label": `${t().chart}: ${$("name").textContent}, ${taka(s.latest)}` });
  const { ticks, digits } = niceTicks(lo, hi, 4);
  for (const v of ticks) g.append(svg("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: "var(--line)" }),
    svg("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, num(v, { minimumFractionDigits: digits, maximumFractionDigits: digits })));
  const years = x1 - x0 > 3.2 * 365 * 864e5, starts = [];
  for (let d = new Date(x0); d <= x1; d = new Date(Date.UTC(d.getUTCFullYear() + (years ? 1 : 0), years ? 0 : d.getUTCMonth() + 1, 1))) if (d > x0) starts.push(+d);
  const every = Math.ceil(starts.length / Math.max(1, Math.floor((W - m.l) / 64)));
  starts.forEach((d, k) => { if (k % every === 0 && x(d) < W - 20) g.append(svg("text", { x: x(d), y: H - 8, "text-anchor": "middle" }, when(d, years ? { year: "numeric" } : new Date(d).getUTCMonth() === 0 ? { month: "short", year: "2-digit" } : { month: "short" }))); });
  if (ahead.length) {
    g.append(svg("path", { fill: "var(--pink)", "fill-opacity": .2, d: "M" + [...ahead.map(a => [a.x, a.hi]), ...ahead.slice().reverse().map(a => [a.x, a.lo])].map(([u, v]) => `${x(u)},${y(v)}`).join("L") + "Z" }),
      svg("path", { fill: "none", stroke: "var(--pink)", "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round", d: "M" + ahead.filter(a => a.x <= s.start + CALL * WEEK).map(a => `${x(a.x)},${y(a.p)}`).join("L") }));
  }
  let d = "", prev = -9;
  for (const p of past) { d += `${p.k === prev + 1 ? "L" : "M"}${x(p.x)},${y(p.v)}`; prev = p.k; }
  g.append(svg("path", { d, fill: "none", stroke: "var(--teal)", "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round" }));
  for (const a of ahead.slice(1)) g.append(svg("circle", { cx: x(a.x), cy: y(a.p), r: a.x === s.start + state.h * WEEK ? 8 : 5, ...(a.x > s.start + CALL * WEEK ? { fill: "var(--card)", stroke: "var(--pink)" } : { fill: "var(--pink)", stroke: "var(--card)" }), "stroke-width": 2.5 }));
  g.append(svg("circle", { cx: x(s.start), cy: y(s.latest), r: 6, fill: "var(--teal)", stroke: "var(--card)", "stroke-width": 2 }),
    svg("text", { x: x(s.start) - 4, y: y(s.latest) - 14, "text-anchor": "end", class: "strong" }, taka(s.latest)));
  const hair = svg("line", { y1: m.t, y2: H - m.b, stroke: "var(--dim)", visibility: "hidden" });
  g.append(hair);
  box.replaceChildren(g);

  const stops = [...past, ...ahead.slice(1)];
  let at = past.length - 1;
  const show = k => {
    at = k; const p = stops[k], r = g.getBoundingClientRect();
    for (const e of ["x1", "x2"]) hair.setAttribute(e, x(p.x));
    hair.setAttribute("visibility", "visible");
    $("tip").replaceChildren(el("b", {}, taka(p.v ?? p.p)), `${when(p.x, s.source === "wfp" ? { month: "long", year: "numeric" } : { day: "numeric", month: "short", year: "numeric" })}${p.v === undefined ? ` · ${t().likely}: ${span(p)}` : ""}`);
    $("tip").hidden = false;
    const w = $("tip").offsetWidth, left = r.left + x(p.x) * r.width / W;
    $("tip").style.left = `${Math.min(Math.max(8, left + (left > innerWidth / 2 ? -w - 12 : 12)), innerWidth - w - 8)}px`;
    $("tip").style.top = `${Math.max(8, r.top + 8)}px`;
  };
  const hide = () => { $("tip").hidden = true; hair.setAttribute("visibility", "hidden"); };
  const nearest = e => { const r = g.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width; return stops.reduce((b, p, k) => Math.abs(x(p.x) - px) < Math.abs(x(stops[b].x) - px) ? k : b, 0); };
  g.onpointermove = g.onpointerdown = e => show(nearest(e));
  g.onpointerleave = g.onblur = hide;
  g.onfocus = () => { if (g.matches(":focus-visible")) show(at); };
  g.onkeydown = e => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); show(Math.min(Math.max(at + k, 0), stops.length - 1)); } };
}

function drawTable(s) {
  const row = (cells, tag = "td") => el("tr", {}, ...cells.map(c => el(tag, {}, c)));
  const date = x => when(x, s.source === "wfp" ? { month: "short", year: "numeric" } : { day: "numeric", month: "short", year: "numeric" });
  const future = s.ahead ? meta.horizons.slice().reverse().map(h => row([`${date(s.start + h * WEEK)} (${t().predicted})`, taka(s.ahead[h].p), span(s.ahead[h])])) : [];
  const past = s.times.map((x, k) => [x, k === s.times.length - 1 ? s.latest : s.history[k]]).filter(([x, v]) => v !== null && x >= since(s)).reverse().map(([x, v]) => row([date(x), taka(v), ""]));
  $("table").replaceChildren(el("table", {}, el("thead", {}, row([t().date, t().price, s.ahead ? t().likely : ""], "th")), el("tbody", {}, ...future, ...past)));
}

/** Price path under an oil shock: the normal forecast moved by (estimated effect x oil change), and a wider range. */
function shocked(s, h, oil) {
  const a = s.ahead[h], table = meta.scenario.effects, known = table[state.key.split("-")[0]];
  const [effect, se] = (known || table.other)[s.type || "retail"][h], x = Math.log(1 + oil), extra = 1.28 * se * x;
  const wider = side => Math.exp(Math.hypot(Math.log(side / a.p), extra));
  const p = a.p * Math.exp(effect * x);
  return { p, lo: p / wider(a.lo), hi: p * wider(a.hi), known: !!known };
}
function drawWhatIf(s) {
  const sc = meta.scenario, h = state.h;
  segment("scenario", Object.entries(t().sc), state.sc, v => ({ sc: v }));
  $("oilBox").hidden = state.sc !== "custom";
  $("oil").value = state.oil;
  $("oilLabel").textContent = t().oil(pct(state.oil / 100, true), num(Math.round(sc.oil_now)));
  if (!s.ahead) { $("ifText").textContent = t().noScenario; $("ifMeters").replaceChildren(); }
  else {
    const oil = state.sc === "custom" ? state.oil / 100 : sc.events[state.sc].oil[h], a = s.ahead[h], b = shocked(s, h, oil), o = pct(oil, true);
    const start = state.sc === "war" ? t().ifWar(o, weeks(h)) : state.sc === "flare" ? t().ifFlare(o, weeks(h)) : t().ifCustom(o);
    const same = Math.abs(b.p / a.p - 1) < .005 || taka(a.p) === taka(b.p);
    $("ifText").textContent = `${start} ${same ? t().ifSame(weeks(h), taka(b.p)) : t().ifMoves(weeks(h), taka(a.p), taka(b.p))}`;
    // One scale for every scenario this item and horizon can show (both events, the slider's ends), so switching
    // scenario or dragging the slider moves only the shocked bar; the bar without the shock stays put.
    const oils = [...Object.values(sc.events).map(e => e.oil[h]), $("oil").min / 100, $("oil").max / 100];
    const frame = [a, ...oils.map(v => shocked(s, h, v))];
    const lanes = [[t().laneNormal, a], [t().laneShock, b]].map(([name, r]) => { const box = el("div", { className: "meter" }); meter(box, r, s.latest, frame, t().likely); return el("div", { className: "lane" }, el("p", {}, name), box); });
    $("ifMeters").replaceChildren(...lanes, el("p", { className: "small" }, b.known ? t().effectKnown(when(ms(sc.history[0]), { year: "numeric" })) : t().effectUnknown));
  }
  const dam = s.source === "dam" ? s : item.series["retail|Dhaka"] || item.series[`retail|${meta.national}`] || Object.values(item.series)[0];
  $("events").replaceChildren(...[["war", "eventWar"], ["flare", "eventFlare"]].map(([k, name]) => {
    const v = dam.events[k]?.[meta.horizons.indexOf(h)];
    return el("div", { className: "event" }, el("span", {}, t()[name]), el("b", {}, v == null ? "–" : pct(v, true)),
      el("small", {}, v == null ? t().eventNone : t().eventAfter(weeks(h), pct(sc.events[k].oil[h], true))));
  }));
}

function drawBars(s) {
  const type = s.type || "retail", rows = Object.entries(item.series).map(([k, d]) => [...k.split("|"), d]).filter(r => r[0] === type).sort((a, b) => a[2].latest - b[2].latest);
  $("compareNote").textContent = t().compareNote;
  const max = Math.max(...rows.map(r => r[2].latest));
  $("bars").replaceChildren(...rows.map(([, p, d]) => el("button", { type: "button", className: "bar", "aria-pressed": s.source === "dam" && p === s.division, onclick: () => go({ division: p, type, source: "dam" }) },
    el("span", {}, place(p)), el("span", { className: "track" }, el("i", { style: `width:${d.latest / max * 80}%` }), el("span", {}, taka(d.latest))))));
}

// ------------------------------------------------------------------ start
async function start() {
  lang = localStorage.getItem("lang") || (navigator.language.startsWith("bn") ? "bn" : "en");
  try { meta = await getJSON("data/index.json"); } catch (e) { fail(); return; }
  state = readHash();
  $("place").onchange = e => go({ division: e.target.value });
  $("oil").oninput = e => go({ oil: +e.target.value });
  $("search").oninput = drawList;
  $("close").onclick = () => $("picker").close();
  $("picker").onclick = e => { if (e.target === $("picker")) $("picker").close(); };
  $("lang").onclick = () => { lang = lang === "bn" ? "en" : "bn"; localStorage.setItem("lang", lang); load(); };
  addEventListener("hashchange", () => { state = readHash(); load(); });
  let width = innerWidth;
  addEventListener("resize", () => { if (item && innerWidth !== width) { width = innerWidth; drawChart(pick()); } });
  addEventListener("scroll", () => { $("tip").hidden = true; }, { passive: true });
  await load();
}
start();
