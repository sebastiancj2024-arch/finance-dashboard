/* The screens of the web app. Figures, ratios and sentences come from data.json, saved by build_site.py.
   Only the valuation is worked out here (valuation.js), because the reader can change its assumptions.
   The part of the address after # says which screen to show: (nothing) = companies, #aapl = one company,
   #compare-aapl-msft = compare, #valuation, #ratios, #grocers and #about. */
import { growthNeeded, schedule, YEARS } from "./valuation.js";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const main = $("#main .wrap");
const esc = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

let data, companies, ratios, scored;
let grocers = null;                      // the grocery project, from grocers.json
let yearIndex = 4;                       // which of the five years is showing, 4 = latest
let last = "AAPL";                       // the last company opened, highlighted on the Ratios screen
let listState = { sector: "", sort: "score", saved: false };
let trendKey = "margin";                 // the ratio in the Compare chart
let assume = { required: .09, later: .03, start: "latest" };  // the valuation's assumptions

const find = ticker => companies.find(c => c.ticker === String(ticker).toUpperCase());
const latest = company => company.years.at(-1);
const link = company => `#${company.ticker.toLowerCase()}`;

/* ---------- Saved companies (kept in this browser only) ---------- */
let saved = new Set();
try { saved = new Set(JSON.parse(localStorage.getItem("saved") || "[]")); } catch { /* private mode */ }
function toggleSaved(ticker) {
  if (!saved.delete(ticker)) saved.add(ticker);
  try { localStorage.setItem("saved", JSON.stringify([...saved])); } catch { /* private mode */ }
}

/* ---------- Formats ---------- */
function money(value, currency = "USD") {
  if (value == null) return "n/a";
  const size = Math.abs(value), sign = (value < 0 ? "−" : "") + (currency === "CAD" ? "C$" : "$");
  return sign + (size >= 1e12 ? (size / 1e12).toFixed(2) + "T" : (size / 1e9).toFixed(1) + "B");
}
const percent = value => `${Math.round(value * 100)}%`.replace("-0%", "0%").replace("-", "−");
const owner = name => name.endsWith("'s") ? name : name + (name.endsWith("s") ? "'" : "'s");  // Apple's, McDonald's, Waste Connections'
const day = iso => new Date(iso + "T12:00:00").toLocaleDateString("en-CA", { year: "numeric", month: "long", day: "numeric" });
const tag = ratio => `<span class="tag ${ratio.rating == null ? "" : "r" + ratio.rating}">${esc(ratio.word)}</span>`;
const priceTag = ratio => `<span class="tag">${esc(ratio.word)}</span>`;  // P/E describes the price, so it is not good or bad

const rule = r => r.lowerIsBetter ? `${r.words[2]} is ${r.strong} or less. ${r.words[0]} is above ${r.okay}.` : `${r.words[2]} is ${r.strong} or more. ${r.words[0]} is below ${r.okay}.`;

/* ---------- The score ring: one segment per scored ratio, filled by how many points it earned ---------- */
function ring(year, { label = "", bare = false } = {}) {
  const r = 50, gap = 15, span = 360 / scored.length - gap;
  const point = deg => { const a = (deg - 90) * Math.PI / 180; return `${(60 + r * Math.cos(a)).toFixed(2)} ${(60 + r * Math.sin(a)).toFixed(2)}`; };
  const arc = (from, size) => `M${point(from)}A${r} ${r} 0 0 1 ${point(from + size)}`;
  const width = bare ? 11 : 9.5;
  const segments = scored.map((ratio, i) => {
    const start = i * (span + gap) + gap / 2, { rating } = year.ratios[ratio.key];
    const fill = rating == null ? "" : `<path class="s${rating}" stroke-width="${width}" d="${arc(start, span * [.04, .5, 1][rating])}"/>`;
    return `<path class="t" stroke-width="${width}" d="${arc(start, span)}"${rating == null ? ' stroke-dasharray="0.1 14"' : ""}/>${fill}`;
  }).join("");
  const text = bare ? `<text x="60" y="75" font-size="42">${year.score}</text>`
    : `<text x="60" y="70" font-size="40">${year.score}</text><text class="of" x="60" y="86" font-size="12.5">out of 10</text>`;
  return `<svg class="ring" viewBox="0 0 120 120" role="img" aria-label="${esc(label)} score ${year.score} out of 10">${segments}${text}</svg>`;
}
const parts = year => `<ul class="parts">${scored.map(r => `<li><span>${esc(r.short)}</span>${tag(year.ratios[r.key])}</li>`).join("")}</ul>`;
const chevron = '<svg class="go" viewBox="0 0 10 16" aria-hidden="true"><path d="M2 2l6 6-6 6"/></svg>';

/* ---------- Screen: Companies ---------- */
function home() {
  const show = find(last), sectors = [...new Set(companies.map(c => c.sector))].sort(), all = gaps();
  main.innerHTML = `
  <div class="hero">
    <div>
      <h1 tabindex="-1">How healthy is this company?</h1>
      <p class="lede">Pick one of ${companies.length} well-known companies. See its score, what's behind it, and the numbers from its official annual reports.</p>
      <div class="search">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
        <label class="vh" for="q">Search by company or ticker</label>
        <input id="q" type="text" inputmode="search" placeholder="Search Apple, SHOP, Costco" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-controls="hits" aria-autocomplete="list">
        <ul class="hits" id="hits" role="listbox" aria-label="Companies" hidden></ul>
      </div>
    </div>
    <a class="show" href="${link(show)}">
      <figure>${ring(latest(show), { label: show.name })}</figure>
      <div><h2>${esc(show.name)}</h2>${parts(latest(show))}</div>
    </a>
  </div>
  <section class="panel teaser" aria-labelledby="teaser">
    <div><h2 id="teaser">What is each price counting on?</h2>
      <p class="sub">${gapFinding(all)}. ${esc(owner(all[0].c.name))} price needs the most: ${percent(all[0].need)} a year for ten years.</p>
      <a class="link" href="#valuation">See the valuation</a></div>
    <div>${gapChart(all.filter(r => ["AMZN", "WMT", "NVDA", "AAPL"].includes(r.c.ticker)))}${gapKeys}</div>
  </section>
  ${grocers?.done ? `<a class="panel feature" href="#grocers"><span><b>Which Canadian grocer looks strongest?</b><span class="sub">My comparison of Loblaw, Metro and Empire</span></span>${chevron}</a>` : ""}
  <section aria-label="All companies">
    <div class="tools">
      <h2>All companies</h2>
      <div>
        <button class="pill" id="only-saved" aria-pressed="${listState.saved}">${star}Saved</button>
        <span class="pick"><label class="vh" for="sector">Sector</label><select id="sector"><option value="">All sectors</option>${sectors.map(s => `<option${s === listState.sector ? " selected" : ""}>${esc(s)}</option>`).join("")}</select></span>
        <span class="pick"><label class="vh" for="sort">Sort by</label><select id="sort">${[["score", "Highest score"], ["growth", "Fastest growth"], ["margin", "Highest margin"], ["revenue", "Largest revenue"], ["name", "Name"]].map(([v, t]) => `<option value="${v}"${v === listState.sort ? " selected" : ""}>${t}</option>`).join("")}</select></span>
      </div>
    </div>
    <div class="list" id="list"></div>
    <p class="small sub" style="margin-top:14px">Each ring has five parts: growth, margin, return on equity, short-term bills and debt load. A full green part is strong, a half amber part is okay and a red dot is weak.</p>
  </section>`;
  drawList();
  $("#sector").onchange = e => { listState.sector = e.target.value; drawList(); };
  $("#sort").onchange = e => { listState.sort = e.target.value; drawList(); };
  $("#only-saved").onclick = e => { listState.saved = !listState.saved; e.currentTarget.setAttribute("aria-pressed", listState.saved); drawList(); };
  search();
  return "Finance Dashboard";
}

function drawList() {
  const { sector, sort, saved: onlySaved } = listState;
  const value = { score: c => latest(c).score, growth: c => latest(c).ratios.growth.value, margin: c => latest(c).ratios.margin.value, revenue: c => latest(c).revenue }[sort];
  const rows = companies.filter(c => (!sector || c.sector === sector) && (!onlySaved || saved.has(c.ticker)))
    .sort((a, b) => (value ? value(b) - value(a) : 0) || a.name.localeCompare(b.name));
  $("#list").innerHTML = rows.length ? `
    <div class="row top" aria-hidden="true"><span></span><span>Company</span><span class="v">Revenue</span><span class="v">Growth</span><span class="v">Profit margin</span><span></span></div>
    ${rows.map(c => { const y = latest(c); return `
    <a class="row" href="${link(c)}">
      ${ring(y, { label: c.name, bare: true })}
      <span><b>${esc(c.name)}</b><span class="small sub">${esc(c.sector)}</span></span>
      <span class="v hide">${money(y.revenue, c.currency)}</span>
      <span class="v hide">${y.ratios.growth.text}</span>
      <span class="v hide">${y.ratios.margin.text}</span>
      <span class="v phone">${{ growth: y.ratios.growth.text, revenue: money(y.revenue, c.currency) }[sort] || y.ratios.margin.text}<span class="small sub">${{ growth: "growth", revenue: "revenue" }[sort] || "margin"}</span></span>
      ${chevron}
    </a>`; }).join("")}` : `<p class="empty">${onlySaved && saved.size ? "None of your saved companies are in this sector." : "Nothing saved yet. Open a company and choose Save."}</p>`;
}

function search() {
  const box = $("#q"), list = $("#hits");
  let hits = [], active = 0;
  const draw = () => {
    const text = box.value.trim().toLowerCase();
    hits = text ? companies.filter(c => c.ticker.toLowerCase().startsWith(text) || c.fullName.toLowerCase().includes(text)) : [];
    active = Math.min(active, Math.max(hits.length - 1, 0));
    list.innerHTML = hits.map((c, i) => `<li role="option" id="hit${i}" aria-selected="${i === active}" data-go="${link(c)}"><span>${esc(c.fullName)}</span><span class="small sub">${c.ticker}</span></li>`).join("")
      || `<li role="option" aria-disabled="true"><span class="sub">Not one of the ${companies.length} companies here</span></li>`;
    list.hidden = !text;
    box.setAttribute("aria-expanded", !!text);
    if (hits.length) box.setAttribute("aria-activedescendant", "hit" + active); else box.removeAttribute("aria-activedescendant");
    if (hits.length) $("#hit" + active).scrollIntoView({ block: "nearest" });
  };
  box.oninput = () => { active = 0; draw(); };
  box.onkeydown = e => {
    if (e.key === "Enter" && hits[active]) location.hash = link(hits[active]);
    else if (e.key === "Escape") { box.value = ""; draw(); }
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && hits.length) {
      e.preventDefault(); active = (active + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length; draw();
    }
  };
  box.onblur = () => setTimeout(() => { list.hidden = true; }, 150);
  list.onpointerdown = e => { const hit = e.target.closest("[data-go]"); if (hit) { e.preventDefault(); location.hash = hit.dataset.go; } };
}

/* ---------- Screen: one company ---------- */
const star = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.6 9.7l5.8-.8z"/></svg>';

function companyScreen(c) {
  last = c.ticker;
  main.innerHTML = `
  <div class="head">
    <div>
      <a class="link back" href="#"><svg viewBox="0 0 9 15" aria-hidden="true"><path d="M7.5 1.5l-6 6 6 6"/></svg>Companies</a>
      <h1 tabindex="-1">${esc(c.name)}</h1>
      <p class="sub" id="meta" style="margin-top:8px"></p>
    </div>
    <div class="acts">
      <button class="pill" id="save" aria-pressed="${saved.has(c.ticker)}">${star}<span>${saved.has(c.ticker) ? "Saved" : "Save"}</span></button>
      <a class="pill" href="#compare-${c.ticker.toLowerCase()}-${rival(c).ticker.toLowerCase()}">Compare</a>
    </div>
  </div>
  <div id="year"></div>`;
  drawYear(c);
  $("#save").onclick = e => {
    toggleSaved(c.ticker);
    e.currentTarget.setAttribute("aria-pressed", saved.has(c.ticker));
    $("span", e.currentTarget).textContent = saved.has(c.ticker) ? "Saved" : "Save";
  };
  return `${c.name} · Finance Dashboard`;
}

/* The company most worth comparing with: the first one in the same sector, or a big one. */
const rival = c => find(c.peers[0]) || find(c.ticker === "WMT" ? "COST" : "WMT");

function drawYear(c) {
  const y = c.years[yearIndex], before = c.years[yearIndex - 1];
  const change = before && y.profit > 0 && before.profit > 0 ? y.profit / before.profit - 1 : null;
  const signed = v => `${v < 0 ? "−" : "+"}${percent(Math.abs(v))} in a year`;
  $("#meta").textContent = `${c.ticker} · ${c.sector} · Fiscal year ended ${day(y.end)}`;
  $("#year").innerHTML = `
  <section class="panel health" aria-label="Score">
    <figure>${ring(y, { label: c.name })}</figure>
    <div>
      <h2>${esc(y.verdict)}</h2>
      <p class="said">${esc(y.summary)}</p>
      <ul class="why">${scored.map(r => `<li><b style="font-weight:600">${esc(r.name)}</b><span class="sub">${esc(y.ratios[r.key].reading)}</span>${tag(y.ratios[r.key])}</li>`).join("")}</ul>
    </div>
  </section>
  <dl class="facts num">
    <div><dt>Revenue</dt><dd>${money(y.revenue, c.currency)}<small>${signed(y.ratios.growth.value)}</small></dd></div>
    <div><dt>Net profit</dt><dd>${money(y.profit, c.currency)}<small>${change == null ? (y.profit < 0 ? "A loss" : before && before.profit < 0 ? "After a loss the year before" : "") : signed(change)}</small></dd></div>
    <div><dt>Free cash flow</dt><dd>${money(y.freeCash, c.currency)}<small>After ${money(y.capitalSpending, c.currency)} of capital spending</small></dd></div>
    <div><dt>Market value</dt><dd>${money(y.marketValue)}<small>${c.currency === "CAD" ? "In US dollars, at year-end" : "At year-end"}</small></dd></div>
  </dl>
  <section class="panel" aria-labelledby="money-title">
    <div class="title"><h2 id="money-title">Revenue and profit</h2><p class="keys"><span><i class="c1"></i>Revenue</span><span><i class="c2"></i>Net profit</span></p></div>
    ${moneyBars(c)}
    <p class="small sub" style="margin-top:14px">Billions of ${c.currency === "CAD" ? "Canadian" : "US"} dollars. Choose a year to see the whole page for that year.</p>
  </section>
  ${pricePanel(c, yearIndex)}
  <section class="block"><h2>The six ratios</h2><p class="sub">Five of them make up the score. P/E describes the price of the stock, so it doesn't count.</p>
    <div class="cards">${ratios.map(r => card(c, y, r)).join("")}</div>
  </section>
  ${figures(c)}`;
  $$("[data-year]").forEach(b => { b.onclick = () => { yearIndex = +b.dataset.year; const at = scrollY; drawYear(c); scrollTo(0, at); $(`[data-year="${yearIndex}"]`).focus({ preventScroll: true }); }; });
  $$("[data-math]").forEach(b => { b.onclick = () => sheet(c, y, ratios.find(r => r.key === b.dataset.math)); });
  $("#csv").onclick = () => downloadFigures(c);
  const priceMath = $("#price-math"); if (priceMath) priceMath.onclick = () => priceSheet(c, yearIndex);
}

/* Bars share one zero line, so a loss hangs below it. */
function moneyBars(c) {
  const values = c.years.flatMap(y => [y.revenue, y.profit]), top = Math.max(...values), low = Math.min(...values, 0);
  const room = low < 0 ? 80 : 90, scale = room / (top - low), zero = 10 + top * scale;
  const billions = value => (value < 0 ? "−" : "") + (Math.abs(value) / 1e9).toFixed(top < 1e11 ? 1 : 0);
  const bar = (value, side, color) => {
    const size = Math.abs(value) * scale, at = value < 0 ? zero : zero - size, x = side ? 52 : 10;
    return `<span class="${color}${value < 0 ? " neg" : ""}" style="left:${x}%;top:${at}%;height:${Math.max(size, .8)}%"></span>
      <em style="left:${side ? 46 : 4}%;top:calc(${value < 0 ? at + size : at}% ${value < 0 ? "+ 7px" : "- 18px"})">${billions(value)}</em>`;
  };
  return `<div class="bars">${c.years.map((y, i) => `<button data-year="${i}" aria-pressed="${i === yearIndex}" aria-label="${y.year}: revenue ${money(y.revenue, c.currency)}, net profit ${money(y.profit, c.currency)}">
    <span class="plot">${bar(y.revenue, 0, "c1")}${bar(y.profit, 1, "c2")}</span><span class="yr">${y.year}</span></button>`).join("")}</div>`;
}

function card(c, y, r) {
  const now = y.ratios[r.key], values = c.years.map(v => v.ratios[r.key].value).filter(v => v != null);
  const top = Math.max(...values, 0), low = Math.min(...values, 0), all = top - low || 1;
  const bars = c.years.map((v, i) => {
    const value = v.ratios[r.key].value, size = Math.abs(value) / all * 100;
    return `<div class="${i === yearIndex ? "on" : ""}" title="${v.year}: ${v.ratios[r.key].text}"><span>${value == null ? "" : `<i class="${value < 0 ? "neg" : ""}" style="height:${size}%;${value < 0 ? `top:${top / all * 100}%` : `bottom:${-low / all * 100}%`}"></i>`}</span>${String(v.year).slice(2)}</div>`;
  }).join("");
  return `<article class="card">
    <header><h3>${esc(r.name)}</h3>${r.scored ? tag(now) : priceTag(now)}</header>
    <p class="big">${now.text}</p>
    <p>${esc(now.reading)}</p>
    ${values.length ? `<div class="mini" aria-hidden="true">${bars}</div>` : ""}
    <div class="foot"${values.length ? "" : ' style="margin-top:auto"'}><span class="small sub">Typical peer${yearIndex < 4 ? " today" : ""} ${c.typical[r.key]}</span><button class="link" data-math="${r.key}" aria-label="Show the math for ${esc(r.name)}">Show the math</button></div>
  </article>`;
}

/* Every figure behind the page, with a link to the annual report it came from. */
function figures(c) {
  const digits = v => Math.abs(v) >= 1e12 ? 0 : 1;
  const billions = v => v == null ? "n/a" : (v / 1e9).toLocaleString("en-CA", { minimumFractionDigits: digits(v), maximumFractionDigits: digits(v) }).replace("-", "−");
  const rows = [["Revenue", "revenue"], ["Net profit", "profit"], ["Cash from operations", "operatingCash"], ["Capital spending", "capitalSpending"], ["Free cash flow", "freeCash"],
    ["Total assets", "assets"], ["Total liabilities", "liabilities"], ["Shareholders' equity", "equity"], [`Market value${c.currency === "CAD" ? " (US$)" : ""}`, "marketValue"]];
  const cell = (text, i) => `<td${i === yearIndex ? ' class="on"' : ""}>${text}</td>`;
  return `<section class="block"><h2>The figures</h2><p class="sub">Billions of ${c.currency === "CAD" ? "Canadian" : "US"} dollars, except profit per share. Each year links to the annual report it came from.</p>
    <div class="panel"><table class="figures"><caption class="vh">${esc(c.name)}, five fiscal years</caption>
      <thead><tr><td></td>${c.years.map((y, i) => `<th scope="col"${i === yearIndex ? ' class="on"' : ""}>${y.year}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(([name, key]) => `<tr><th scope="row">${name}</th>${c.years.map((y, i) => cell(billions(y[key]), i)).join("")}</tr>`).join("")}
      <tr><th scope="row">Profit per share</th>${c.years.map((y, i) => cell(y.eps.toFixed(2).replace("-", "−"), i)).join("")}</tr>
      <tr><th scope="row">Annual report</th>${c.years.map((y, i) => cell(`<a href="${esc(y.report)}" aria-label="${y.year} annual report on SEC.gov">SEC</a>`, i)).join("")}</tr></tbody></table>
    <div class="foot"><span class="small sub">For Excel or Google Sheets</span><button class="link" id="csv">Download these figures</button></div></div>
  </section>`;
}

/* The five years as a CSV file, in full dollars instead of billions. */
function downloadFigures(c) {
  const columns = [["Fiscal year", "year"], ["Year ended", "end"], ["Revenue", "revenue"], ["Net profit", "profit"], ["Cash from operations", "operatingCash"], ["Capital spending", "capitalSpending"],
    ["Free cash flow", "freeCash"], ["Total assets", "assets"], ["Total liabilities", "liabilities"], ["Shareholders' equity", "equity"], ["Market value (US$)", "marketValue"], ["Profit per share", "eps"], ["Annual report", "report"]];
  const lines = [[...columns.map(([name]) => name), "Currency"], ...c.years.map(y => [...columns.map(([, key]) => y[key] ?? ""), c.currency])];
  const file = URL.createObjectURL(new Blob([lines.map(line => line.join(",")).join("\r\n") + "\r\n"], { type: "text/csv" }));
  Object.assign(document.createElement("a"), { href: file, download: `${c.ticker.toLowerCase()}-figures.csv` }).click();
  setTimeout(() => URL.revokeObjectURL(file), 1000);
}

function openSheet(title, body) {
  const box = $("#sheet");
  box.innerHTML = `<div class="in">
    <header><h2 id="sheet-title">${esc(title)}</h2><button class="x" aria-label="Close"><span><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 2l8 8M10 2l-8 8"/></svg></span></button></header>${body}</div>`;
  $(".x", box).onclick = () => box.close();
  box.onclick = e => { if (e.target === box) box.close(); };
  box.showModal(); box.scrollTop = 0;
}

/* Return on equity is margin x how hard the assets work x how much of them is borrowed (the DuPont method). */
function drivers(y) {
  const parts = [[percent(y.profit / y.revenue), "profit margin"], [(y.revenue / y.assets).toFixed(2), "sales per $1 of assets"], [(y.assets / y.equity).toFixed(1), "assets per $1 of equity"]];
  return `<h3>What drives it</h3><p class="drivers num">${parts.map(([value, name]) => `<span><b>${value}</b>${name}</span>`).join("<i>×</i>")}</p>`;
}

function sheet(c, y, r) {
  const now = y.ratios[r.key];
  openSheet(r.name, `
    <p class="sub">${esc(r.what)}</p>
    <div class="sum num">${esc(now.math)}<strong>${now.value == null ? "n/a" : "= " + now.text}</strong>${now.value == null ? `<span class="small sub">${esc(now.reading)}</span>` : ""}</div>
    ${r.key === "roe" && now.value != null ? drivers(y) : ""}
    <table><caption class="vh">${esc(c.name)}, last five years</caption>${c.years.slice().reverse().map(v => `<tr><th scope="row">${v.year}</th><td>${v.ratios[r.key].text}</td></tr>`).join("")}</table>
    <p class="small sub" style="margin-top:16px">${rule(r)} The typical peer is ${c.typical[r.key]}, the middle value of ${c.peers.length ? `the other ${esc(c.sector.toLowerCase())} companies here (${c.peers.join(", ")})` : "the other companies here"}.</p>
    <a class="link" href="${esc(y.report)}">${esc(owner(c.name))} ${y.year} annual report on SEC.gov</a>`);
}

/* ---------- Valuation ---------- */

/** Free cash flow in US dollars: one year's, or the average of up to three. */
function startingCash(c, i) {
  const years = c.years.slice(assume.start === "average" ? Math.max(0, i - 2) : i, i + 1);
  return years.reduce((sum, y) => sum + y.freeCash / y.usdRate, 0) / years.length;
}
const needed = (c, i = 4) => growthNeeded(startingCash(c, i), c.years[i].marketValue, assume);
const yearly = (from, to, years) => from > 0 && to > 0 ? (to / from) ** (1 / years) - 1 : null;
const salesGrowth = c => yearly(c.years[0].revenue, c.years[4].revenue, 4);
const salesWords = v => percent(v) === "0%" ? "Its sales were about flat over the last four years." : `Its sales ${v < 0 ? "fell" : "grew"} ${percent(Math.abs(v))} a year over the last four years.`;
const assumed = () => `${+(assume.required * 100).toFixed(1)}% a year`;

/** What makes this company's figure look higher or lower than it should. */
function caveat(c, y) {
  const reinvested = y.capitalSpending / y.operatingCash, others = 1 - y.equity / (y.assets - y.liabilities);
  if (reinvested >= .6 && y.freeCash > 0) return `It put ${percent(reinvested)} of its cash from operations into buildings and equipment. That keeps free cash flow low for now, so the growth needed looks higher than usual.`;
  if (y.equity > 0 && others >= .1) return `About ${percent(others)} of its equity belongs to other owners who aren't counted in the market value, so the real growth needed is higher.`;
  return "";
}

const priceTitle = growth => growth == null ? "There's no free cash flow to value" : growth < -.005 ? `The price holds up even if cash shrinks ${percent(-growth)} a year`
  : percent(growth) === "0%" ? "The price needs no growth in cash" : `The price needs cash to grow ${percent(growth)} a year`;

function pricePanel(c, i) {
  const y = c.years[i], growth = needed(c, i), cash = startingCash(c, i), now = percent(growth || 0);
  if (growth == null) return `<section class="panel stack"><h2>${priceTitle(null)}</h2><p class="said">${esc(c.name)} spent more cash than it brought in${assume.start === "average" ? " over these years" : " that year"}, so this test doesn't work. Try another year.</p></section>`;
  const since = i < 4 ? yearly(y.freeCash, c.years[4].freeCash, 4 - i) : null;
  const check = i === 4 ? salesWords(salesGrowth(c)) : since == null ? "" : `Since then, it has actually ${since < 0 ? "fallen" : "grown"} ${percent(Math.abs(since))} a year.`;
  const path = growth < -.005 ? `could shrink about ${percent(-growth)} a year` : now === "0%" ? "could stay flat" : `would have to grow about ${now} a year`;
  const past = c.years.slice(0, i + 1).map(v => ({ year: v.year, cash: v.freeCash / v.usdRate })), future = schedule(cash, growth, assume).years.map(v => ({ year: y.year + v.n, cash: v.cash, next: true }));
  const bars = [...past, ...future], here = past.length - 1, top = Math.max(...bars.map(b => b.cash)), low = Math.min(...bars.map(b => b.cash), 0), all = top - low;
  return `<section class="panel stack" aria-labelledby="price-title">
    <div class="title"><h2 id="price-title">${priceTitle(growth)}</h2><p class="keys"><span><i class="c2"></i>Reported</span><span><i class="c3"></i>Needed</span></p></div>
    <p class="said">To be worth its market value of ${money(y.marketValue)} and earn investors ${assumed()}, ${esc(owner(c.name))} free cash flow of ${money(cash)}${c.currency === "CAD" ? " in US dollars" : ""} ${path} for ten years. ${check}</p>
    <div class="runway" role="img" aria-label="Free cash flow: ${money(cash)} in ${y.year}, ${money(bars.at(-1).cash)} needed by ${bars.at(-1).year}">
      ${bars.map((b, n) => { const mark = n === here || n === bars.length - 1, clear = Math.max(0, ...bars.slice(n - 1, n + 2).map(o => o.cash)); return `<div${mark ? ' class="mark"' : ""}><span><i class="${b.next ? "c3" : "c2"}${b.cash < 0 ? " neg" : ""}" style="height:${Math.max(Math.abs(b.cash) / all * 100, 1)}%;${b.cash < 0 ? `top:${top / all * 100}%` : `bottom:${-low / all * 100}%`}"></i>${mark ? `<em style="bottom:calc(${(clear - low) / all * 100}% + 6px)">${money(b.cash)}</em>` : ""}</span>${String(b.year).slice(2)}</div>`; }).join("")}</div>
    ${caveat(c, y) ? `<p class="small sub" style="margin-top:16px">${esc(caveat(c, y))}</p>` : ""}
    <div class="foot"><a class="link" href="#valuation">Compare all companies</a><button class="link" id="price-math">Show the math</button></div>
  </section>`;
}

function priceSheet(c, i) {
  const y = c.years[i], cash = startingCash(c, i), growth = needed(c, i), plan = schedule(cash, growth, assume);
  openSheet("What the price needs", `
    <p class="sub">Cash that arrives later is worth less today, because investors could earn ${assumed()} elsewhere. The growth rate is right when all of it adds up to the market value.</p>
    <div class="sum num">Free cash flow ${money(cash)}, growing ${(growth * 100).toFixed(1).replace("-", "−")}% a year<strong>= ${money(plan.total)}</strong></div>
    <table class="num"><thead><tr><th scope="col">Year</th><th scope="col" class="r">Free cash flow</th><th scope="col" class="r">Worth today</th></tr></thead><tbody>
      ${plan.years.map(v => `<tr><th scope="row">${y.year + v.n}</th><td>${money(v.cash)}</td><td>${money(v.today)}</td></tr>`).join("")}
      <tr><th scope="row">After ${y.year + YEARS}</th><td>+${+(assume.later * 100).toFixed(1)}% a year</td><td>${money(plan.after)}</td></tr></tbody></table>
    <p class="small sub" style="margin-top:16px">${percent(plan.after / plan.total)} of the value comes from the years after ${y.year + YEARS}, which is why small changes in the assumptions matter so much.</p>
    <a class="link" href="#valuation">Change the assumptions</a>`);
}

function valuationScreen() {
  const slider = (key, label, min, max) => `<div><label for="${key}">${label}</label><output for="${key}"></output><input type="range" id="${key}" min="${min}" max="${max}" step="0.5" value="${assume[key] * 100}"></div>`;
  main.innerHTML = `
  <div class="head"><div><h1 tabindex="-1">What is each price counting on?</h1>
    <p class="lede">Every market value assumes something about the future. This works out how fast each company's cash would have to grow to be worth its price.</p></div></div>
  <section class="panel dials" aria-label="Assumptions">
    ${slider("required", "Yearly return investors want", 7, 12)}
    ${slider("later", "Growth after year ten", 1, 4)}
    <div><span id="start-label">Cash to start from</span><p class="seg" role="group" aria-labelledby="start-label">${[["latest", "Latest year"], ["average", "3-year average"]].map(([v, t]) => `<button data-start="${v}">${t}</button>`).join("")}</p></div>
  </section>
  <section class="block"><h2 id="count" aria-live="polite"></h2>${gapKeys}
    <div class="panel gaps" id="gaps"></div></section>
  <section class="block prose"><h2>How it works</h2>
    <p>This is a discounted cash flow model run backwards. The usual version guesses how fast a company will grow and gets a value. This one starts from the market value and finds the growth that explains it.</p>
    <p>Free cash flow is the cash a company brings in from its business, minus what it spends on buildings and equipment. It grows at one rate for ten years, then at the slower rate you choose.</p>
    <p><b>What it can't tell you:</b> whether a price is right. Cash can grow faster than sales if margins improve, one-off payments can distort a single year, and paying staff in shares makes free cash flow look better than it is. Market values are from each company's fiscal year-end, not today.</p></section>`;
  const draw = () => {
    for (const key of ["required", "later"]) $(`output[for=${key}]`).textContent = `${+(assume[key] * 100).toFixed(1)}%`;
    $$("[data-start]").forEach(b => b.setAttribute("aria-pressed", b.dataset.start === assume.start));
    const rows = gaps(); $("#count").textContent = gapFinding(rows); $("#gaps").innerHTML = gapChart(rows);
  };
  for (const key of ["required", "later"]) $("#" + key).oninput = e => { assume[key] = e.target.value / 100; draw(); };
  $$("[data-start]").forEach(b => { b.onclick = () => { assume.start = b.dataset.start; draw(); }; });
  draw();
  return "Valuation · Finance Dashboard";
}

/* Every company's past sales growth and the cash growth its price needs, highest need first. */
const gaps = () => companies.map(c => ({ c, past: salesGrowth(c), need: needed(c) })).sort((a, b) => (b.need ?? -9) - (a.need ?? -9));
const gapFinding = rows => `${rows.filter(r => r.need > r.past).length} of ${rows.length} companies need cash to grow faster than their sales have`;

/* One line per company, from how fast sales grew to how fast cash would have to. */
function gapChart(rows) {
  const every = rows.flatMap(r => [r.past, r.need ?? 0]), step = .2;
  const max = Math.ceil(Math.max(...every) / step - .25) * step, min = Math.min(0, Math.floor(Math.min(...every) * 20) / 20);
  const X = v => `${(v - min) / (max - min) * 100}%`, ticks = Array.from({ length: Math.round(max / step) + 1 }, (_, i) => i * step);
  const axis = `<div class="gap axis" aria-hidden="true"><span></span><span class="line">${ticks.map(v => `<em style="left:${X(v)}">${percent(v)}</em>`).join("")}</span><span></span></div>`;
  return axis + rows.map(({ c, past, need }) => {
    const text = need == null ? "n/a" : percent(need);
    const marks = need == null ? "" : `<i class="join" style="left:${X(Math.min(past, need))};right:calc(100% - ${X(Math.max(past, need))})"></i><i class="dot need" style="left:${X(need)}"></i>`;
    return `<a class="gap" href="${link(c)}" aria-label="${esc(c.name)}: sales grew ${percent(past)} a year, the price needs ${text}"><b>${esc(c.name)}</b>
      <span class="line">${ticks.map(v => `<i class="tick" style="left:${X(v)}"></i>`).join("")}<i class="dot past" style="left:${X(past)}"></i>${marks}</span><span class="num">${text}</span></a>`;
  }).join("");
}
const gapKeys = '<p class="keys long"><span><i class="dot past"></i>Sales growth a year, last four years</span><span><i class="dot need"></i>Cash growth the price needs</span></p>';

/* ---------- Screen: About ---------- */
function aboutScreen() {
  main.innerHTML = `
  <div class="head"><div><h1 tabindex="-1">About this project</h1><p class="lede">Finance Dashboard is a project by Sebastian Cabrera. It turns ${companies.length} companies' annual reports into something you can read in a minute.</p></div></div>
  <div class="panel prose about">
    <section><h2>Not financial advice</h2><div>
    <p>This site is for learning. It isn't financial, investment, tax or legal advice, and nothing on it is a recommendation to buy or sell anything. The scores and growth figures come from simple rules and assumptions. A figure can be wrong or out of date, so check the company's own report before relying on it.</p></div></section>
    <section><h2>Where the numbers come from</h2><div>
    <p><b>Company figures</b> are from annual reports filed with the <a href="https://www.sec.gov/search-filings">US Securities and Exchange Commission</a>, which are public. Every year in a company's table links to its report. Six companies don't report total liabilities, so for them it is total assets minus equity.</p>
    ${grocers?.done ? `<p><b>The three grocers</b> don't file with the SEC. Their figures were typed in by hand from the annual reports on their own sites, with the page number beside each one. Their share prices are closing prices from <a href="https://finance.yahoo.com">Yahoo Finance</a>.</p>` : ""}
    <p><b>Market values</b> are from <a href="https://stockanalysis.com">stockanalysis.com</a>, at each company's fiscal year-end.</p>
    <p><b>Exchange rates</b> are from the <a href="https://www.bankofcanada.ca/rates/exchange/">Bank of Canada</a>, at year-end. They're only used for Canadian Pacific Kansas City, which reports in Canadian dollars.</p>
    <p>The figures were last updated on ${esc(data.updated)}, and compared with the SEC's own database on that date. Market values have only one source.</p></div></section>
    <section><h2>Limits</h2><div>
    <p>The cut-offs behind the score are the same for every company, so a railway or a grocery store can score low and still be run well. A "typical peer" is the middle of a few companies here, not a whole industry. Fiscal years end on different dates, so two companies' latest years don't cover the same months.</p></div></section>
    <section><h2>Names and trademarks</h2><div>
    <p>Company names and tickers are only used to identify the companies. They belong to their owners. This project isn't connected with or endorsed by any of them, the SEC or the sources above.</p></div></section>
    <section><h2>Your privacy</h2><div>
    <p>There are no accounts, cookies, ads or trackers. Companies you save stay in your own browser. The service that hosts this site may keep standard visitor logs.</p></div></section>
    <section><h2>Code and font</h2><div>
    <p>The code is on <a href="https://github.com/sebastiancj2024-arch/finance-dashboard">GitHub</a>. The font is Inter, used under the <a href="inter-license.txt">SIL Open Font License</a>.</p></div></section>
  </div>`;
  return "About · Finance Dashboard";
}

/* ---------- Screen: Compare ---------- */
function compareScreen(a, b) {
  const chooser = (c, other, id, color, name) => `<div class="side">
    <figure>${ring(latest(c), { label: c.name })}</figure>
    <div style="width:100%"><span class="small sub"><i class="dot" style="background:var(${color})"></i>${c.ticker}</span>
      <span class="pick" style="margin:6px 0 12px;width:100%"><label class="vh" for="${id}">${name}</label><select id="${id}">${companies.slice().sort((x, z) => x.name.localeCompare(z.name)).map(o => `<option value="${o.ticker}"${o === c ? " selected" : ""}${o === other ? " disabled" : ""}>${esc(o.name)}</option>`).join("")}</select></span>
      <p class="sub small">${esc(latest(c).verdict)} ${priceTitle(needed(c))}.</p></div></div>`;
  main.innerHTML = `
  <div class="head"><h1 tabindex="-1">Compare two companies</h1></div>
  <div class="duo">${chooser(a, b, "a", "--a", "First company")}${chooser(b, a, "b", "--b", "Second company")}</div>
  <section class="block"><h2>${esc(finding(a, b))}</h2><p class="sub">Only scored ratios that both companies have are counted. Choose one to see five years of it.</p>
    <div class="vs"><div class="pairs" id="pairs"></div><div class="panel trend" id="trend"></div></div>
  </section>`;
  const go = () => { location.hash = `#compare-${$("#a").value}-${$("#b").value}`.toLowerCase(); };
  $("#a").onchange = go; $("#b").onchange = go;
  drawPairs(a, b);
  return `${a.name} and ${b.name} · Finance Dashboard`;
}

function leader(a, b, r) {
  const x = latest(a).ratios[r.key], y = latest(b).ratios[r.key];
  if (x.value == null || y.value == null || x.text === y.text) return null;
  return (x.value > y.value) !== r.lowerIsBetter ? a : b;
}
function finding(a, b) {
  const shared = scored.filter(r => [a, b].every(c => latest(c).ratios[r.key].value != null));
  const wins = shared.map(r => leader(a, b, r)).filter(Boolean), first = wins.filter(c => c === a).length, second = wins.length - first;
  if (first === second) return `${a.name} and ${b.name} each lead on ${first} of ${shared.length} ratios`;
  return `${first > second ? a.name : b.name} leads on ${Math.max(first, second)} of ${shared.length} ratios`;
}

function drawPairs(a, b) {
  $("#pairs").innerHTML = ratios.map(r => {
    const x = latest(a).ratios[r.key], y = latest(b).ratios[r.key], top = Math.max(Math.abs(x.value || 0), Math.abs(y.value || 0)) || 1;
    const best = r.scored ? leader(a, b, r) : null;
    const line = (c, v, color) => `<span><i style="width:${v.value == null ? 0 : Math.abs(v.value) / top * 100}%;background:var(${color});${v.value == null ? "min-width:0" : v.value < 0 ? "opacity:.4" : ""}"></i><b class="${best === c ? "win" : ""}"><span class="vh">${esc(c.name)} </span>${v.text}</b></span>`;
    return `<button data-key="${r.key}" aria-pressed="${r.key === trendKey}"><span>${esc(r.name)}</span><span class="two">${line(a, x, "--a")}${line(b, y, "--b")}</span></button>`;
  }).join("");
  $$("[data-key]").forEach(el => { el.onclick = () => { trendKey = el.dataset.key; $$("[data-key]").forEach(o => o.setAttribute("aria-pressed", o === el)); drawTrend(a, b); }; });
  drawTrend(a, b);
}

function drawTrend(a, b) {
  const box = $("#trend"); if (!box) return;
  const r = ratios.find(o => o.key === trendKey);
  box.innerHTML = `<h3 style="font-size:1.25rem">${esc(r.name)}</h3><p class="sub small" style="margin:4px 0 18px">${esc(r.what)}</p><div class="plotbox"></div>
    <p class="small sub" style="margin-top:12px">Points sit on each company's real year-end date.${r.scored ? ` ${r.lowerIsBetter ? "Lower" : "Higher"} is stronger.` : ""}</p>`;
  const holder = $(".plotbox", box), W = holder.clientWidth, H = innerWidth > 900 ? 296 : 250, pad = { l: 46, r: 58, t: 14, b: 28 };
  const lines = [[a, "--a"], [b, "--b"]].map(([c, color]) => ({ c, color, points: c.years.filter(y => y.ratios[r.key].value != null).map(y => ({ x: +new Date(y.end), v: y.ratios[r.key].value, text: y.ratios[r.key].text, end: y.end })) }));
  const every = lines.flatMap(l => l.points);
  if (!every.length) { holder.innerHTML = '<p class="empty">Neither company has this ratio, because their equity is negative.</p>'; return; }
  const top = Math.max(...every.map(p => p.v), 0), low = Math.min(...every.map(p => p.v), 0);
  const step = [1, 2, 2.5, 5, 10].map(m => m * 10 ** Math.floor(Math.log10((top - low) / 4))).find(s => (top - low) / s <= 5);
  const max = Math.ceil(top / step - 1e-9) * step, min = Math.floor(low / step + 1e-9) * step;
  const x0 = Math.min(...every.map(p => p.x)), x1 = Math.max(...every.map(p => p.x));
  const X = v => pad.l + (v - x0) / (x1 - x0 || 1) * (W - pad.l - pad.r), Y = v => pad.t + (max - v) / (max - min) * (H - pad.t - pad.b);
  const percent = /%$/.test(every[0].text), show = v => (percent ? `${Math.round(v * 100)}%` : `${+v.toFixed(2)}`).replace("-", "−");
  let svg = "";
  for (let v = min; v <= max + step / 2; v += step) svg += `<line x1="${pad.l}" x2="${W - pad.r + 8}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${pad.l - 10}" y="${Y(v) + 4}" text-anchor="end">${show(v)}</text>`;
  for (let year = new Date(x0).getFullYear() + 1; +new Date(year, 0, 1) <= x1; year++) svg += `<text x="${X(+new Date(year, 0, 1))}" y="${H - 4}" text-anchor="middle">${year}</text>`;
  const ends = lines.filter(l => l.points.length).map(l => ({ ...l, y: Y(l.points.at(-1).v) })).sort((p, q) => p.y - q.y);
  if (ends.length === 2 && ends[1].y - ends[0].y < 17) { const mid = (ends[0].y + ends[1].y) / 2; ends[0].y = mid - 8.5; ends[1].y = mid + 8.5; }
  for (const l of ends) svg += `<path d="M${l.points.map(p => `${X(p.x).toFixed(1)} ${Y(p.v).toFixed(1)}`).join("L")}" fill="none" stroke="var(${l.color})" stroke-width="2.5" stroke-linejoin="round"/>
    ${l.points.map(p => `<circle cx="${X(p.x)}" cy="${Y(p.v)}" r="4.5" fill="var(${l.color})" stroke="var(--card)" stroke-width="2"><title>${esc(l.c.name)}, ${day(p.end)}: ${p.text}</title></circle>`).join("")}
    <text class="n" x="${X(l.points.at(-1).x) + 11}" y="${l.y + 5}">${l.c.ticker}</text>`;
  holder.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${esc(r.name)} over five years for ${esc(a.name)} and ${esc(b.name)}">${svg}</svg>`;
}

/* ---------- Screen: Ratios ---------- */
function ratiosScreen() {
  main.innerHTML = `
  <div class="head"><div><h1 tabindex="-1">What the ratios mean</h1>
    <p class="lede">Every dot is one of the ${companies.length} companies in its latest year. ${esc(find(last).name)} is the blue one. Dots on the right edge are higher than the scale goes.</p></div></div>
  <div class="guide">${ratios.map(r => `<section class="panel" aria-labelledby="g-${r.key}">
    <div class="title"><h2 id="g-${r.key}">${esc(r.name)}</h2>${r.scored ? "" : '<span class="tag">Not in the score</span>'}</div>
    <p class="sub">${esc(r.what)}</p><div class="swarm" data-swarm="${r.key}"></div></section>`).join("")}
  </div>
  <section class="block"><h2>How the score works</h2>
    <p class="sub" style="max-width:44em">Each of the five scored ratios earns 2 points if it's strong, 1 if it's okay and 0 if it's weak. The points are scaled to a score out of 10. A ratio that can't be worked out is left out. The cut-offs are the same for every company, so a railway or a grocery store can score low and still be run well.</p></section>`;
  drawSwarms();
  return "What the ratios mean · Finance Dashboard";
}

/* Dots at the same place stack up instead of hiding each other. Extreme values stop at the edge. */
function drawSwarms() {
  $$("[data-swarm]").forEach(box => {
    const r = ratios.find(o => o.key === box.dataset.swarm), W = box.clientWidth;
    const points = companies.map(c => ({ c, ...latest(c).ratios[r.key] })).filter(p => p.value != null).sort((p, q) => p.value - q.value);
    const [okay, strong] = r.cutoffs, sorted = points.map(p => p.value), usual = sorted[Math.floor(sorted.length * .84)];
    const min = Math.min(sorted[0], 0), max = Math.max(usual, okay, strong) * 1.15;
    const X = v => 12 + (Math.min(Math.max(v, min), max) - min) / (max - min) * (W - 24);
    const placed = [];
    for (const p of points) { let level = 0; const x = X(p.value); while (placed.some(o => o.level === level && Math.abs(o.x - x) < 17)) level++; placed.push({ ...p, x, level }); }
    const levels = Math.max(...placed.map(p => p.level)) + 1, H = Math.max(levels, 3) * 18 + 18;
    const cuts = [okay, strong].sort((p, q) => p - q), order = r.lowerIsBetter ? [2, 1, 0] : [0, 1, 2], edges = [0, X(cuts[0]), X(cuts[1]), W];
    const widths = order.map((_, i) => edges[i + 1] - edges[i]), text = v => r.okay.endsWith("%") ? `${Math.round(v * 100)}%` : `${v}`;
    const labels = [r.words[order[0]] + (widths[0] > 120 ? `, under ${text(cuts[0])}` : ""), widths[1] > 100 ? `${r.words[1]}, ${text(cuts[0])} to ${text(cuts[1])}` : widths[1] > 66 ? r.words[1] : "", `${r.words[order[2]]}, over ${text(cuts[1])}`];
    const narrow = W < 560;  // no room for labels under each zone, so say the rule in one sentence
    box.style.height = `${H + 28}px`;
    box.innerHTML = `<div class="zones${r.scored ? "" : " plain"}">${order.map((z, i) => `<span class="z${z}" style="flex:0 0 ${Math.max(widths[i] - (i < 2 ? 3 : 0), 0)}px"></span>`).join("")}</div>
      ${narrow ? `<span class="zlab" style="left:0">${esc(rule(r))}</span>` : labels.map((t, i) => t ? `<span class="zlab" style="left:${edges[i] + (i ? 2 : 0)}px">${esc(t)}</span>` : "").join("")}
      ${placed.map(p => `<a class="dotx${p.c.ticker === last ? " me" : ""}" href="${link(p.c)}" style="left:${p.x}px;top:${H - 24 - p.level * 18}px" data-tip="${esc(p.c.name)}: ${p.text}${p.value > max ? " (off the scale)" : ""}" aria-label="${esc(p.c.name)}, ${p.text}"></a>`).join("")}`;
    const tip = el => { $(".tip", box)?.remove(); if (!el) return; const t = document.createElement("span"); t.className = "tip"; t.textContent = el.dataset.tip; box.append(t); const half = t.offsetWidth / 2; t.style.left = `${Math.min(Math.max(el.offsetLeft + 8, half), W - half)}px`; t.style.top = `${el.offsetTop - 6}px`; };
    box.onpointerover = e => tip(e.target.closest(".dotx")); box.onpointerleave = () => tip(null);
    box.onfocusin = e => tip(e.target.closest(".dotx")); box.onfocusout = () => tip(null);
  });
}

/* ---------- Screen: Grocers, the comparison of three Canadian grocery companies ---------- */
const onePlace = value => value == null ? "–" : `${(value * 100).toFixed(1)}%`.replace("-0.0%", "0.0%").replace("-", "−");
const times = value => value == null ? "–" : value.toFixed(1);
const typed = (value, digits = 0) => value == null ? "–" : value.toLocaleString("en-CA", { minimumFractionDigits: digits, maximumFractionDigits: digits }).replace("-", "−");
const written = (key, question) => grocers.answers[key] ? grocers.answers[key].split(/\n+/).map(p => `<p class="wrote">${esc(p)}</p>`).join("") : `<p class="sub">Not written yet. ${question}</p>`;

/* Two bars for each company on one shared scale. A negative value goes left of the zero line. */
function pairBars(first, second, show) {
  const values = grocers.companies.flatMap(c => [first(c), second(c)]).map(v => v ?? 0), top = Math.max(...values, 0), low = Math.min(...values, 0), all = top - low || 1;
  const bar = (v, color) => `<span class="track"><i class="${color}" style="left:${(Math.min(v ?? 0, 0) - low) / all * 100}%;width:${v == null ? 0 : Math.max(Math.abs(v) / all * 100, .6)}%"></i></span><b>${show(v)}</b>`;
  return `<ul class="grocers num">${grocers.companies.map(c => `<li><h3>${esc(c.name)}</h3><div>${bar(first(c), "c2")}${bar(second(c), "c1")}</div></li>`).join("")}</ul>`;
}

function grocersScreen() {
  const { companies: shops, progress: p, checks, done, priceDate } = grocers;
  const result = (name, how, get, show) => `<tr><th scope="row">${name}<span class="small sub">${how}</span></th>${shops.map(c => `<td>${show(get(c.results))}</td>`).join("")}</tr>`;
  const year = (i, key, name, how) => result(name, how, r => r[key][i], onePlace);
  const part = (key, title, question, finding, names, chart) => `<section class="panel note" aria-labelledby="g-${key}"><div><h2 id="g-${key}">${title}</h2>${written(key, question)}</div>
    <div><h3>${finding}</h3><p class="keys"><span><i class="c2"></i>${names[0]}</span><span><i class="c1"></i>${names[1]}</span></p>${chart}</div></section>`;
  const rows = [["Weeks in the year", "weeks", 0], ["Sales", "sales", 0], ["Net earnings", "profit", 1], ["Adjusted net earnings", "adjusted_profit", 1], ["Diluted EPS ($)", "eps", 2], ["Adjusted diluted EPS ($)", "adjusted_eps", 2]];
  main.innerHTML = `
  <div class="head"><div><h1 tabindex="-1">Which Canadian grocer looks strongest?</h1>
    <p class="lede">Loblaw, Metro and Empire, which owns Sobeys, compared on growth, profit and share price.</p></div></div>
  ${done ? "" : `<section class="panel draft" aria-labelledby="draft"><h2 id="draft">This is a draft</h2>
    <p class="said">${p.figures} of ${p.allFigures} figures, ${p.pages} of ${p.allPages} page numbers and ${p.answers} of ${p.allAnswers} written answers are in. The menu links to this page once everything is filled in and nothing below needs checking.</p>
    ${checks.length ? `<h3>Check these</h3><ul>${checks.map(c => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</section>`}
  <section class="panel answer" aria-labelledby="g-answer"><h2 id="g-answer">My answer</h2>${written("answer", "Which company looks strongest, and does its share price seem reasonable?")}</section>
  ${part("growth", "Growth", "Who grew fastest, and does the answer change when you compare sales per week?", "Sales growth in the latest year", ["Whole year", "Per week"], pairBars(c => c.results.growth, c => c.results.growth_per_week, onePlace))}
  ${part("profit", "Profit", "Who keeps the most from each dollar of sales?", "Net margin in the latest year", ["Reported", "Adjusted"], pairBars(c => c.results.margins[0], c => c.results.adjusted_margins[0], onePlace))}
  ${part("price", "Share price", "Which shares cost the most for each dollar of profit?", `Price-to-earnings (P/E)${priceDate ? `, ${day(priceDate)}` : ""}`, ["Reported", "Adjusted"], pairBars(c => c.results.pe, c => c.results.adjusted_pe, times))}
  <section class="panel answer" aria-labelledby="g-risk"><h2 id="g-risk">What could prove me wrong</h2>${written("risk", "Name one risk, and one thing these numbers can't tell you.")}</section>
  <section class="block"><h2>All the results</h2><p class="sub">"Adjusted" figures are the company's own version of profit, without items it considers unusual.</p>
    <div class="panel"><table class="figures three"><caption class="vh">Results for the three companies</caption><thead><tr><td></td>${shops.map(c => `<th scope="col">${esc(c.name)}</th>`).join("")}</tr></thead><tbody>
      ${result("Sales growth, latest year", "Sales ÷ year before − 1", r => r.growth, onePlace)}
      ${result("Sales growth per week", "Average weekly sales ÷ year before − 1", r => r.growth_per_week, onePlace)}
      ${result("Sales growth, year before", "The same, one year earlier", r => r.growth_before, onePlace)}
      ${result("Average growth, two years", "The steady yearly rate", r => r.growth_average, onePlace)}
      ${year(0, "margins", "Net margin, latest year", "Net earnings ÷ sales")}${year(1, "margins", "Net margin, year before", "")}${year(2, "margins", "Net margin, two years before", "")}
      ${year(0, "adjusted_margins", "Adjusted margin, latest year", "Adjusted net earnings ÷ sales")}${year(1, "adjusted_margins", "Adjusted margin, year before", "")}${year(2, "adjusted_margins", "Adjusted margin, two years before", "")}
      ${result("P/E", "Share price ÷ diluted EPS", r => r.pe, times)}
      ${result("Adjusted P/E", "Share price ÷ adjusted diluted EPS", r => r.adjusted_pe, times)}</tbody></table></div></section>
  <section class="block"><h2>The figures</h2><p class="sub">Millions of Canadian dollars, except per share. The last column is the page of the annual report.</p>
    <div class="sources">${shops.map(c => `<div class="panel"><table class="figures"><caption>${esc(c.name)}</caption><thead><tr><td></td>${c.years.map(y => `<th scope="col">${esc(y.year.replace("Fiscal ", ""))}</th>`).join("")}<th scope="col">Page</th></tr></thead><tbody>
      ${rows.map(([name, key, digits]) => `<tr><th scope="row">${name}</th>${c.years.map(y => `<td>${typed(y[key], digits)}</td>`).join("")}<td>${esc(c.pages[key]) || "–"}</td></tr>`).join("")}</tbody></table>
      <div class="foot"><span class="small sub">Share price ${c.price == null ? "–" : "$" + c.price.toFixed(2)}</span><a class="link" href="${esc(c.report)}">Annual report</a></div></div>`).join("")}</div>
    <p class="small sub" style="margin-top:16px">Loblaw's sales and earnings leave out PC Financial, but its EPS covers the whole company because the share price does too. The three fiscal years end in different months, so "latest year" doesn't cover the same dates.</p></section>`;
  return "Which Canadian grocer looks strongest? · Finance Dashboard";
}

/* ---------- Which screen to show ---------- */
let screen = "", listScroll = 0;            // so going back returns to the same place in the list
addEventListener("scroll", () => { if (screen === "home") listScroll = scrollY; }, { passive: true });

function route(moveFocus = true) {
  if ($("#sheet").open) $("#sheet").close();
  const [name, x, y] = location.hash.slice(1).toLowerCase().split("-");
  const came = screen; let here = "home", title;
  screen = "";
  if (name === "compare") {
    here = "compare";
    const a = find(x) || find(last); let b = find(y); if (!b || b === a) b = rival(a);
    title = compareScreen(a, b);
  } else if (name === "ratios") { here = "ratios"; title = ratiosScreen(); }
  else if (name === "valuation") { here = "valuation"; title = valuationScreen(); }
  else if (name === "grocers" && grocers) { here = "grocers"; title = grocersScreen(); }
  else if (name === "about") { here = "about"; title = aboutScreen(); }
  else if (find(name)) { yearIndex = 4; title = companyScreen(find(name)); here = "company"; }
  else title = home();
  document.title = title;
  $$("#nav a").forEach(a => a.dataset.nav === (here === "company" ? "home" : here) ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (moveFocus) { $("h1", main)?.focus({ preventScroll: true }); scrollTo(0, here === "home" && came === "company" ? listScroll : 0); }
  screen = here;
}

/* Links to "#" don't fire hashchange when the address has no # yet, so handle them here. */
document.addEventListener("click", e => {
  const a = e.target.closest("a[href^='#']"); if (!a) return;
  if (a.hasAttribute("data-skip")) { e.preventDefault(); $("#main").focus(); return; }
  if (a.getAttribute("href") === "#") { e.preventDefault(); if (location.hash) location.hash = ""; else route(); }
});
addEventListener("hashchange", () => route());
let width = innerWidth, wait;
addEventListener("resize", () => {
  if (innerWidth === width) return;
  width = innerWidth; clearTimeout(wait);
  wait = setTimeout(() => { if ($("#pairs")) $("#a") && drawTrend(find($("#a").value), find($("#b").value)); if ($("[data-swarm]")) drawSwarms(); }, 120);
});

const get = file => fetch(file).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all([get("data.json"), get("grocers.json").catch(() => null)]).then(([json, project]) => {
  data = json; grocers = project; $("[data-nav=grocers]").hidden = !grocers?.done; companies = json.companies; ratios = json.ratios;
  const short = { growth: "Growth", margin: "Margin", roe: "Return", current: "Short-term", de: "Debt load" };
  ratios.forEach(r => { r.short = short[r.key] || r.name; });
  scored = ratios.filter(r => r.scored);
  $("#updated").textContent = `Data updated ${data.updated}.`;
  route(false);
}).catch(() => { main.innerHTML = '<p class="loading">The company data didn\'t load. Check your connection and refresh the page.</p>'; });
