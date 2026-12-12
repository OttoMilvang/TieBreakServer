// Draws the answer from the pairing service. Returns HTML; every text from the
// file goes through esc().

import { esc } from "../../js/util.js";

// ctx: { model, mode }  mode "check" compares Gacrux with the file, "pair" shows Gacrux only

function nameOf(ctx, cid) {
  const c = ctx.model.byCid.get(cid);
  return c ? c.name : "";
}

// A real competitor from the file: not the PAB (cid 0) and not the BLOB
// (cid n+1, which stands for all players below the score level)
function isCompetitor(ctx, cid) {
  return ctx.model.byCid.has(cid);
}

function levelScores(result) {
  let list = result.level2score || [];
  if (Array.isArray(list[0])) list = list[0];   // the server wraps the list in one more list
  return list;
}

function num(value) {
  const n = Number.parseFloat(value);
  return Number.isNaN(n) ? 0 : n;
}

function sameList(a, b) {
  return a.length === b.length && a.every((x, i) => x === b[i]);
}

// ---------- Pairs ----------

// Start number (and BSN) of one competitor; black has them after the name
function competitorCell(ctx, cid, bsn, black) {
  if (!cid) return `<span class="pname">bye (PAB)</span>`;
  const b = bsn && bsn[cid] !== undefined ? `<span class="bsn" title="Bracket sequence number">${esc(bsn[cid])}</span>` : "";
  const no = `<span class="cno">${esc(cid)}</span>`;
  const name = `<span class="pname">${esc(nameOf(ctx, cid))}</span>`;
  return black ? name + b + no : no + b + name;
}

// Three cells for one pair: white to the left, dash in the middle, black to the right
function pairCells(ctx, pair, bsn, sep) {
  const first = sep ? " sep" : "";
  if (!pair) return `<td class="pw${first}"></td><td class="pd"></td><td class="pb"></td>`;
  return `<td class="pw${first}">${competitorCell(ctx, pair[0], bsn, false)}</td>` +
    `<td class="pd">&ndash;</td>` +
    `<td class="pb">${competitorCell(ctx, pair[1], bsn, true)}</td>`;
}

const HEAD_GACRUX = "Pairing from Gacrux";
const HEAD_FILE = "Pairing from tournament file";

function pairsHead(ctx, extra) {
  return `<tr><th>Bd</th><th colspan="3">${HEAD_GACRUX}</th>` +
    (ctx.mode === "check" ? `<th colspan="3" class="sep">${HEAD_FILE}</th>` : "") +
    (extra ? "<th></th>" : "") + `</tr>`;
}

// "same", "colour" (same players, other colours) or "diff"
function compare(p, c) {
  if (p && c && p[0] === c[0] && p[1] === c[1]) return "same";
  if (p && c && p[0] === c[1] && p[1] === c[0]) return "colour";
  return "diff";
}

function colourRules(brackets) {
  const rules = new Map();
  for (const b of brackets || []) {
    for (const p of b.pairs || []) rules.set(p.w + "-" + p.b, p.colorrule);
  }
  return rules;
}

// Every board of the round, Gacrux to the left and the file to the right
function renderPairs(ctx, result) {
  const gac = result.pairs || [];
  const file = result.current || [];
  const rules = colourRules(result.pairing);
  const rows = [];
  const n = ctx.mode === "check" ? Math.max(gac.length, file.length) : gac.length;
  for (let i = 0; i < n; i++) {
    const p = gac[i];
    const c = file[i];
    if (ctx.mode === "pair") {
      rows.push(`<tr><td class="num">${i + 1}</td>${pairCells(ctx, p)}</tr>`);
      continue;
    }
    const how = compare(p, c);
    let tag = "";
    if (how === "colour") {
      const rule = p ? rules.get(p[0] + "-" + p[1]) : "";
      tag = `<span class="tag colour">colours${rule ? " &middot; " + esc(rule) : ""}</span>`;
    } else if (how === "diff") {
      tag = `<span class="tag diff">differs</span>`;
    }
    rows.push(`<tr class="${how === "same" ? "" : how}"><td class="num">${i + 1}</td>` +
      pairCells(ctx, p) + pairCells(ctx, c, null, true) + `<td class="l">${tag}</td></tr>`);
  }
  const head = pairsHead(ctx, ctx.mode === "check");
  if (!rows.length) return `<p class="hint">No pairs.</p>`;
  return `<div class="tscroll"><table class="grid pairs"><thead>${head}</thead><tbody>${rows.join("")}</tbody></table></div>`;
}

// ---------- Competitors ----------

function renderCompetitors(ctx, result) {
  const all = (result.competitors || []).filter(c => isCompetitor(ctx, c.cid));
  // TPN: start number order, counting only players ready for pairing or with rounds in pairing
  const tpn = new Map();
  for (const c of [...all].sort((a, b) => a.cid - b.cid)) {
    if (c.rfp || c.rip > 0) tpn.set(c.cid, tpn.size + 1);
  }
  const list = all.sort((a, b) => num(b.acc) - num(a.acc) || a.cid - b.cid);
  const rows = list.map(c => `<tr class="${c.rfp ? "" : "absent"}">` +
    `<td class="num">${esc(c.cid)}</td>` +
    `<td class="num">${esc(tpn.get(c.cid) ?? "")}</td>` +
    `<td class="l name">${esc(nameOf(ctx, c.cid))}</td>` +
    `<td>${esc(c.pts)}</td>` +
    `<td>${esc(c.acc)}</td>` +
    `<td title="Ready for pairing">${c.rfp ? "&#10003;" : "&ndash;"}</td>` +
    `<td>${FLOAT[(c.flt || 0) % 4]}</td><td>${FLOAT[Math.floor((c.flt || 0) / 4) % 4]}</td>` +
    `<td>${esc(c.cod)}</td>` +
    `<td class="code l">${esc(c.csq).replace(/ /g, "&nbsp;")}</td></tr>`).join("");
  return `<div class="tscroll"><table class="grid">` +
    `<thead><tr><th>SNo</th><th title="Tournament pairing number">TPN</th><th class="l">Name</th>` +
    `<th title="Points">PTS</th><th title="Points with acceleration">ACC</th><th title="Ready for pairing">RFP</th>` +
    `<th title="Float last round: D down, U up">FLT1</th><th title="Float two rounds ago">FLT2</th>` +
    `<th title="Colour difference">COD</th><th class="l" title="Colour sequence">CSQ</th></tr></thead>` +
    `<tbody>${rows}</tbody></table></div>` +
    `<p class="legend-note">Before the round. Sorted by ACC, then start number. Grey rows are not ready for pairing.</p>`;
}

// ---------- Score brackets ----------

const FLOAT = ["", "D", "U", "B"];

function opponents(bracket) {
  const map = new Map();
  if (!bracket) return map;
  for (const p of bracket.pairs || []) {
    map.set(p.w, p.b ? p.b + "w" : "PAB");
    if (p.b) map.set(p.b, p.w + "b");
  }
  for (const d of bracket.downfloaters || []) map.set(d, "down");
  return map;
}

function sortedPairs(bracket) {
  return [...((bracket && bracket.pairs) || [])].sort((a, b) => a.board - b.board);
}

function qualityText(value) {
  if (value === null || value === undefined) return "";
  return Array.isArray(value) ? value.join(", ") : String(value);
}

function renderQuality(ctx, gac, file) {
  const source = (gac && gac.quality) || (file && file.quality) || {};
  let first = null;
  const rows = [];
  for (const key of Object.keys(source)) {
    const g = qualityText(gac && gac.quality ? gac.quality[key] : null);
    const f = qualityText(file && file.quality ? file.quality[key] : null);
    if (!g && !f) continue;
    const differs = ctx.mode === "check" && g !== f;
    if (differs && first === null) first = key;
    rows.push({ key, g, f, first: differs && first === key });
  }
  if (!rows.length) return "";
  const body = rows.map(r => `<tr class="${r.first ? "first" : ""}"><td class="code">${esc(r.key)}</td>` +
    `<td class="code">${esc(r.g)}</td>` + (ctx.mode === "check" ? `<td class="code">${esc(r.f)}</td>` : "") + `</tr>`).join("");
  const head = `<tr><th class="l">Criterion</th><th class="l">${HEAD_GACRUX}</th>${ctx.mode === "check" ? `<th class="l">${HEAD_FILE}</th>` : ""}</tr>`;
  const note = first ? `<p class="legend-note">The first criterion that differs is ${esc(first)}.</p>` : "";
  return `<div><h4>Quality criteria</h4><div class="tscroll"><table class="grid quality"><thead>${head}</thead><tbody>${body}</tbody></table></div>${note}</div>`;
}

// One round of a competitor's history: opponent and colour (12w), forfeit (12+ / 12-),
// pab, or a bye without opponent (Z, H, F)
function historyText(rec) {
  if (!rec) return "";
  if (!rec.opponent) {
    if (rec.played !== false) return "pab";   // PAB: played, with no opponent
    if (rec.result === "W") return "F";
    if (rec.result === "D") return "H";
    return "Z";
  }
  if (rec.played === false) return rec.opponent + (rec.result === "W" ? "+" : "-");
  return rec.opponent + (rec.color || "").toLowerCase();
}

function renderBracket(ctx, result, gac, file, scores) {
  const base = gac || file;
  const cids = [...new Set([...((gac && gac.competitors) || []), ...((file && file.competitors) || [])])];
  if (!cids.length) return "";
  const byCid = new Map((result.competitors || []).map(c => [c.cid, c]));
  const bsn = base.bsne || {};
  const gPairs = sortedPairs(gac);
  const fPairs = sortedPairs(file);
  const gDown = (gac && gac.downfloaters) || [];
  const fDown = (file && file.downfloaters) || [];
  const key = list => list.map(p => p.w + "-" + p.b).join(" ");
  const differs = ctx.mode === "check" &&
    (!gac || !file || key(gPairs) !== key(fPairs) || !sameList(gDown, fDown) ||
     !sameList(gac.competitors || [], file.competitors || []));

  const score = scores[base.scorelevel];
  const players = cids.filter(c => isCompetitor(ctx, c)).length;
  const tag = ctx.mode !== "check" ? "" :
    differs ? `<span class="tag diff">differs</span>` : `<span class="tag ok">equal</span>`;
  const summary = `<summary><b>Bracket ${esc(score !== undefined ? score : "?")}</b>` +
    `<span class="round-note">scorelevel ${esc(base.scorelevel)} &middot; ${players} ${ctx.model.isTeam ? (players === 1 ? "team" : "teams") : (players === 1 ? "player" : "players")}` +
    `${base.pab ? " &middot; PAB bracket" : ""}</span>${tag}</summary>`;

  // Members of the bracket
  const gOpp = opponents(gac);
  const fOpp = opponents(file);
  // History: the rounds before the round being paired
  const history = Array.from({ length: Math.max(0, (result.round || 1) - 1) }, (_, i) => i + 1);
  const historyCells = cid => {
    const c = ctx.model.byCid.get(cid);
    return history.map(r => `<td class="code num${r === 1 ? " hist-first" : ""}">${esc(historyText(c && c.results[r]))}</td>`).join("");
  };
  const members = cids.map(cid => byCid.get(cid) || { cid })
    .filter(c => isCompetitor(ctx, c.cid))
    .sort((a, b) => (b.scorelevel || 0) - (a.scorelevel || 0) || a.cid - b.cid)
    .map(c => `<tr><td class="num">${esc(c.cid)}</td><td>${esc(bsn[c.cid] ?? "")}</td>` +
      `<td class="l name">${esc(nameOf(ctx, c.cid))}</td><td>${esc(c.acc)}</td>` +
      `<td class="code">${esc(gOpp.get(c.cid) || "")}</td>` +
      (ctx.mode === "check" ? `<td class="code">${esc(fOpp.get(c.cid) || "")}</td>` : "") +
      `<td>${c.top ? "T" : ""}</td><td class="code">${esc(c.cop || "")}</td><td>${esc(c.cod ?? "")}</td>` +
      `<td>${FLOAT[(c.flt || 0) % 4]}</td><td>${FLOAT[Math.floor((c.flt || 0) / 4) % 4]}</td>` +
      historyCells(c.cid) + `</tr>`).join("");
  const memberTable = `<div><h4>Members</h4><div class="tscroll"><table class="grid"><thead><tr>` +
    `<th>SNo</th><th title="Bracket sequence number">BSN</th><th class="l">Name</th><th>ACC</th>` +
    `<th title="Opponent and colour in the pairing from Gacrux">Opp. Gacrux</th>${ctx.mode === "check" ? `<th title="Opponent and colour in the pairing from the tournament file">Opp. file</th>` : ""}` +
    `<th title="Topscorer">T</th><th title="Colour preference">CP</th><th title="Colour difference">CD</th>` +
    `<th title="Float last round: D down, U up">F1</th><th title="Float two rounds ago">F2</th>` +
    history.map(r => `<th class="hist${r === 1 ? " hist-first" : ""}" title="Round ${r}: opponent and colour, + or - forfeit, pab, or bye Z, H, F">${r}</th>`).join("") +
    `</tr></thead>` +
    `<tbody>${members}</tbody></table></div></div>`;

  // Pairs and downfloaters of the bracket
  const n = Math.max(gPairs.length, ctx.mode === "check" ? fPairs.length : 0);
  const rows = [];
  for (let i = 0; i < n; i++) {
    const g = gPairs[i];
    const f = fPairs[i];
    const gp = g ? [g.w, g.b] : null;
    const fp = f ? [f.w, f.b] : null;
    const how = ctx.mode === "check" ? compare(gp, fp) : "same";
    const rule = g && how === "colour" ? ` <span class="tag colour">${esc(g.colorrule || "colours")}</span>` : "";
    rows.push(`<tr class="${how === "same" ? "" : how}"><td class="num">${esc(g ? g.board : f.board)}</td>` +
      pairCells(ctx, gp, bsn) +
      (ctx.mode === "check" ? pairCells(ctx, fp, bsn, true) : "") + `<td class="l">${rule}</td></tr>`);
  }
  // Downfloaters, one per row
  const down = d => d ? competitorCell(ctx, d, bsn, false) : "";
  const nDown = Math.max(gDown.length, ctx.mode === "check" ? fDown.length : 0);
  for (let i = 0; i < nDown; i++) {
    const g = gDown[i];
    const f = fDown[i];
    const differ = ctx.mode === "check" && g !== f;
    rows.push(`<tr class="down${i === 0 ? " first" : ""}${differ ? " diff" : ""}"><td>${i === 0 ? "Down" : ""}</td>` +
      `<td colspan="3" class="pw">${down(g)}</td>` +
      (ctx.mode === "check" ? `<td colspan="3" class="pw sep">${down(f)}</td>` : "") + `<td></td></tr>`);
  }
  const pairTable = rows.length ? `<div><h4>Pairs</h4><div class="tscroll"><table class="grid pairs"><thead>${pairsHead(ctx, true)}</thead>` +
    `<tbody>${rows.join("")}</tbody></table></div></div>` : "";

  return `<details class="bracket${differs ? " differs" : ""}"${differs ? " open" : ""}>${summary}` +
    `<div class="bracket-body">${memberTable}${pairTable}${renderQuality(ctx, gac, file)}</div></details>`;
}

function renderBrackets(ctx, result) {
  const gac = result.pairing || [];
  const file = ctx.mode === "check" ? (result.analysis || []) : [];
  const scores = levelScores(result);
  const parts = [];
  for (let i = 0; i < Math.max(gac.length, file.length); i++) {
    const g = gac[i] || null;
    const f = file[i] || null;
    parts.push(renderBracket(ctx, result, g, f, scores));
  }
  const html = parts.filter(Boolean).join("");
  return html || `<p class="hint">No score brackets.</p>`;
}

// ---------- One round ----------

export function roundStatus(ctx, result) {
  if (ctx.mode === "pair") {
    const n = (result.pairs || []).length;
    return n
      ? { cls: "info", label: `${n} pairs`, note: "" }
      : { cls: "diff", label: "No pairing", note: "Gacrux found no legal pairing for this round." };
  }
  if (result.check) return { cls: "ok", label: "OK", note: "Identical pairing" };
  if (!(result.pairs || []).length) {
    return { cls: "diff", label: "Error", note: "Gacrux found no legal pairing for this round" };
  }
  const gac = result.pairs || [];
  const file = result.current || [];
  let diff = 0;
  let colour = 0;
  for (let i = 0; i < Math.max(gac.length, file.length); i++) {
    const how = compare(gac[i], file[i]);
    if (how === "diff") diff++;
    if (how === "colour") colour++;
  }
  const parts = [];
  if (diff) parts.push(`${diff} ${diff === 1 ? "board differs" : "boards differ"}`);
  if (colour) parts.push(`${colour} ${colour === 1 ? "board has" : "boards have"} other colours`);
  return { cls: "diff", label: "Error", note: parts.join(", ") || "The pairing differs" };
}

export function renderRoundSummary(ctx, result) {
  const s = roundStatus(ctx, result);
  return `<summary><span class="round-title">Round ${esc(result.round)}</span>` +
    `<span class="badge ${s.cls}">${esc(s.label)}</span><span class="round-note">${esc(s.note)}</span></summary>`;
}

export function renderRoundBody(ctx, result) {
  return `<div class="round-body">` +
    `<h3>${ctx.model.isTeam ? "Teams" : "Players"}</h3>${renderCompetitors(ctx, result)}` +
    `<h3>Pairs</h3>${renderPairs(ctx, result)}` +
    `<h3>Score brackets</h3>${renderBrackets(ctx, result)}` +
    `</div>`;
}
