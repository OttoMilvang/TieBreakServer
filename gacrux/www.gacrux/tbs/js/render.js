// Draws the standings table from the model. Returns HTML; every text from the
// file goes through esc().

import { esc } from "../../js/util.js";
export { esc };

// Show a number with a fixed number of decimals, as the server gives it
export function formatNumber(value, decimals) {
  if (value === undefined || value === null || value === "") return "";
  if (typeof value === "boolean") return value ? "T" : "F";
  const num = Number.parseFloat(value);
  if (Number.isNaN(num)) return String(value);
  return decimals > 0 ? num.toFixed(decimals) : String(Math.round(num * 1e6) / 1e6);
}

const ARROW_DOWN = "&#9660;";

// Rounds in the table: up to the round the tie-breaks were calculated after
function shownRounds(model) {
  return model.tbRound && model.tbRound < model.rounds ? model.tbRound : model.rounds;
}

// Letter, css class and description of one result
function describe(game) {
  if (!game || game.result === undefined) return null;
  const vs = game.opponent > 0;
  const played = !!game.played;
  switch (game.result) {
    case "W":
      if (!vs) return played ? { letter: "PAB", cls: "bye", title: "Pairing-allocated bye" } : { letter: "F", cls: "bye", title: "Full-point bye" };
      return played ? { letter: "+", cls: "win", title: "Win" } : { letter: "W", cls: "win", title: "Forfeit win" };
    case "D":
      if (!vs) return played ? { letter: "PAB", cls: "bye", title: "Pairing-allocated bye" } : { letter: "H", cls: "bye", title: "Half-point bye" };
      return played ? { letter: "=", cls: "draw", title: "Draw" } : { letter: "D", cls: "draw", title: "Unplayed draw" };
    case "L":
    case "Z":
      if (!vs) return played ? { letter: "PAB", cls: "bye", title: "Pairing-allocated bye" } : { letter: "Z", cls: "loss", title: "Zero-point bye" };
      return played ? { letter: "-", cls: "loss", title: "Loss" } : { letter: "L", cls: "loss", title: "Forfeit loss" };
    case "P":
      return { letter: "PAB", cls: "bye", title: "Pairing-allocated bye" };
    case "U":
      return { letter: "?", cls: "draw", title: "Unfinished" };
    default:
      return { letter: game.result, cls: "draw", title: "Result " + game.result };
  }
}

function colorClass(game) {
  if (!(game.opponent > 0)) return "cn";
  return game.color === "W" ? "cw" : game.color === "B" ? "cb" : "cn";
}

// The number shown for the opponent follows the order of the table
function opponentNumber(model, cid, order) {
  const c = model.byCid.get(cid);
  if (!c) return String(cid);
  if (order === "rank") return String(c.rank ?? "");
  if (order === "tb" && c.tb) return String(c.tb.rank);
  return String(c.cid);
}

function resultCell(model, game, order, opponentName, withNumber) {
  const d = describe(game);
  if (!d) return "<td></td>";
  let text = d.letter;
  if (withNumber && game.opponent > 0) {
    const width = String(model.competitors.length).length;
    text += opponentNumber(model, game.opponent, order).padStart(Math.max(2, width), "0");
  }
  const title = d.title + (opponentName ? " – " + opponentName : "");
  return `<td><span class="r ${d.cls} ${colorClass(game)}" title="${esc(title)}">${esc(text)}</span></td>`;
}

export function sortedCompetitors(model, order) {
  const list = [...model.competitors];
  const byCid = (a, b) => a.cid - b.cid;
  if (order === "rank") list.sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9) || byCid(a, b));
  else if (order === "tb") list.sort((a, b) => ((a.tb && a.tb.rank) ?? 1e9) - ((b.tb && b.tb.rank) ?? 1e9) || byCid(a, b));
  else list.sort(byCid);
  return list;
}

function header(model, view) {
  const hasTb = model.tiebreaks.length > 0;
  const sortTh = (key, label, cls = "") => {
    const sorted = view.order === key;
    return `<th class="sortable ${sorted ? "sorted" : ""} ${cls}" data-sort="${key}" title="Sort">${label}<span class="arrow">${ARROW_DOWN}</span></th>`;
  };
  let h = "<tr>";
  if (model.isTeam) h += `<th class="toggle" data-team="all" title="Show or hide all boards">${view.openTeams.size ? "&minus;" : "+"}</th>`;
  h += sortTh("rank", "Pl") + sortTh("start", "SNo") + `<th class="name">${model.isTeam ? "Team" : "Name"}</th>`;
  h += model.isTeam ? "<th>MP</th><th>GP</th>" : "<th>Rating</th><th>Pts</th>";
  // Calculated rank after the points and before the rounds, as in TRF
  if (hasTb) h += sortTh("tb", "Rank");
  for (let rd = 1; rd <= shownRounds(model); rd++) h += `<th>${rd}</th>`;
  if (hasTb) {
    model.tiebreaks.forEach((tb, i) => {
      const open = view.openTb.has(i);
      const title = `TB${i + 1}: ${tb.desc || tb.name} – click to ${open ? "hide" : "show"} the calculation`;
      h += `<th class="tbhead ${open ? "open" : ""}" data-tb="${i}" title="${esc(title)}">${esc(tb.desc || tb.name)}</th>`;
    });
  }
  return h + "</tr>";
}

// The cells after the name: points columns, rank, rounds and tie-breaks
function mainRow(model, c, view, alt) {
  const hasTb = model.tiebreaks.length > 0;
  const open = view.openTeams.has(c.cid);
  let r = `<tr class="main ${alt ? "alt" : ""} ${model.isTeam ? "team" : ""}" ${model.isTeam ? `data-team="${c.cid}"` : ""}>`;
  if (model.isTeam) r += `<td class="toggle">${open ? "&minus;" : "+"}</td>`;
  r += `<td class="${view.order === "rank" ? "key" : ""}">${esc(c.rank ?? "")}</td>`;
  r += `<td class="${view.order === "start" ? "key" : ""}">${esc(c.cid)}</td>`;
  r += `<td class="name">${esc(c.name)}</td>`;
  if (model.isTeam) {
    r += `<td class="num">${esc(formatNumber(c.matchPoints, 1))}</td><td class="num">${esc(formatNumber(c.gamePoints, 1))}</td>`;
  } else {
    r += `<td class="num">${esc(c.rating ?? "")}</td><td class="num">${esc(formatNumber(c.gamePoints, 1))}</td>`;
  }
  if (hasTb) r += `<td class="tbrank ${view.order === "tb" ? "key" : ""}">${esc(c.tb ? c.tb.rank : "")}</td>`;
  for (let rd = 1; rd <= shownRounds(model); rd++) {
    const game = c.results[rd];
    const opponent = game && game.opponent > 0 ? model.byCid.get(game.opponent) : null;
    r += resultCell(model, game, view.order, opponent ? opponent.name : "", true);
  }
  if (hasTb) {
    model.tiebreaks.forEach((tb, i) => {
      const score = c.tb ? c.tb.scores[i] : "";
      r += `<td class="num">${esc(formatNumber(score, tb.precision))}</td>`;
    });
  }
  return r + "</tr>";
}

function emptyCells(n) {
  return "<td></td>".repeat(n);
}

function boardRows(model, c) {
  let rows = "";
  const boardPoints = c.tb ? c.tb.boardPoints : {};
  for (let board = 1; board <= model.teamSize; board++) {
    let r = `<tr class="board">${emptyCells(3)}<td class="name">Board ${board}</td>`;
    r += `<td></td><td class="num">${esc(formatNumber(boardPoints[board], 1))}</td>`;
    if (model.tiebreaks.length) r += emptyCells(1);
    for (let rd = 1; rd <= shownRounds(model); rd++) {
      const result = c.results[rd];
      const game = result ? result.games.find(g => g.board === board) : null;
      if (!game) { r += "<td></td>"; continue; }
      const who = [model.playerName.get(game.player), model.playerName.get(game.opponent)].filter(Boolean).join(" vs ");
      r += resultCell(model, game, "start", who, false);
    }
    if (model.tiebreaks.length) r += emptyCells(model.tiebreaks.length);
    rows += r + "</tr>";
  }
  return rows;
}

function calcRow(model, c, i) {
  const tb = model.tiebreaks[i];
  const detail = (c.tb && c.tb.details[i]) || {};
  const cut = detail.cut || [];
  let r = "<tr class=\"calc\">";
  if (model.isTeam) r += "<td></td>";
  r += `<td></td><td>TB${i + 1}</td><td class="name">${esc(detail.desc || tb.desc || tb.name)}</td><td></td><td></td><td></td>`;
  for (let rd = 1; rd <= shownRounds(model); rd++) {
    const value = detail[rd];
    if (value === undefined || value === null) { r += "<td></td>"; continue; }
    let html = esc(value).replace(/\t/g, "<br>");
    if (cut.includes(rd) || cut.includes(String(rd))) html = `<del title="Cut">${html}</del>`;
    r += `<td>${html}</td>`;
  }
  model.tiebreaks.forEach((t, j) => {
    r += j === i ? `<td class="num val">${esc(formatNumber(detail.val, t.precision))}</td>` : "<td></td>";
  });
  return r + "</tr>";
}

export function renderTable(model, view) {
  let body = "";
  sortedCompetitors(model, view.order).forEach((c, n) => {
    body += mainRow(model, c, view, n % 2 === 1);
    if (model.isTeam && view.openTeams.has(c.cid)) body += boardRows(model, c);
    for (const i of [...view.openTb].sort((a, b) => a - b)) {
      if (i < model.tiebreaks.length) body += calcRow(model, c, i);
    }
  });
  return `<thead>${header(model, view)}</thead><tbody>${body}</tbody>`;
}
