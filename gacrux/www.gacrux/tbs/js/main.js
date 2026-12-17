// Tie-break checker: wires the static page in tbs.html to chessserver.

import { callServer, bytesToBase64, detectEncoding, ServerError } from "../../js/api.js";
import { buildModel, attachTiebreaks, rankOrderOf, eventInfo, tournamentName } from "../../js/model.js";
import { renderTable, esc } from "./render.js";

const NUM_TB = 8;
const $ = id => document.getElementById(id);

const state = {
  filename: null,
  bytes: null,      // the file as uploaded
  event: null,      // event from the convert service
  origin: "",       // "origin" in the answer from chessserver (convert)
  model: null,
  view: { order: "start", openTb: new Set(), openTeams: new Set() },
};

// ---------- Status line ----------

function showStatus(kind, title, messages = []) {
  const box = $("status");
  const list = messages.length ? "<ul>" + messages.map(m => `<li>${esc(m)}</li>`).join("") + "</ul>" : "";
  box.className = "status " + kind;
  box.innerHTML = `<strong>${esc(title)}</strong>${list}`;
  box.hidden = false;
}

function clearStatus() {
  $("status").hidden = true;
}

function showError(err) {
  if (err instanceof ServerError) {
    showStatus("error", err.code ? `Error ${err.code}` : "Error", err.messages);
  } else {
    showStatus("error", "Error", [err.message || String(err)]);
    console.error(err);
  }
}

function busy(on) {
  const button = $("calculate");
  button.classList.toggle("busy", on);
  button.disabled = on || !state.bytes;
  button.textContent = on ? "Calculating…" : "Calculate rank";
}

// ---------- Reading the file ----------

async function loadFile(file) {
  if (!file) return;
  state.filename = file.name;
  state.bytes = new Uint8Array(await file.arrayBuffer());
  // A new file starts from its first tournament, not the one chosen in the previous file
  state.event = null;
  state.model = null;
  const label = $("filename");
  label.textContent = file.name;
  label.hidden = false;
  await convert();
}

function encoding() {
  const choice = $("encoding").value;
  return choice === "auto" ? detectEncoding(state.bytes) : choice;
}

function baseCommand(service) {
  return {
    service: service,
    input_file: state.filename,
    base64: bytesToBase64(state.bytes),
    encoding: encoding(),
    tournament_number: String(state.model ? state.model.tournamentNo : 1),
  };
}

// Read the tournament and show the standings in the file
async function convert() {
  clearStatus();
  busy(true);
  try {
    const answer = await callServer(baseCommand("convert"));
    if (!answer.event) throw new ServerError(answer.status ? answer.status.code : 0, ["The server did not return a tournament."]);
    state.event = answer.event;
    state.origin = answer.origin || "";
    state.model = null;
    setTournament(firstTournamentNo(state.event));
    await autoCalculate();
    // Notes from reading the file, unless the calculation reported an error
    const notes = (answer.status && answer.status.error) || [];
    if (notes.length && $("status").hidden) showStatus("info", "Notes from reading the file", notes);
  } catch (err) {
    showError(err);
  } finally {
    busy(false);
  }
}

function firstTournamentNo(event) {
  const t = (event.tournaments || [])[0];
  return t ? t.tournamentNo : 1;
}

function setTournament(tournamentNo) {
  state.model = buildModel(state.event, tournamentNo);
  state.view = { order: "start", openTb: new Set(), openTeams: new Set() };
  fillRankOrder(rankOrderOf(state.model.tournament));
  fillGroups();
  draw();
}

function fillRankOrder(list) {
  for (let i = 1; i <= NUM_TB; i++) $("tb" + i).value = list[i - 1] || "";
}

function fillGroups() {
  const tournaments = state.event.tournaments || [];
  $("groupbox").hidden = tournaments.length < 2;
  $("group").innerHTML = tournaments.map(t =>
    `<option value="${esc(t.tournamentNo)}" ${t.tournamentNo == state.model.tournamentNo ? "selected" : ""}>${esc(tournamentName(t))}</option>`
  ).join("");
}

// ---------- Calculating tie-breaks ----------

// Calculate the rank at once when a tournament is read, if it has a rank order
async function autoCalculate() {
  if (rankOrder().length) await calculate();
}

function rankOrder() {
  const list = [];
  for (let i = 1; i <= NUM_TB; i++) {
    const value = $("tb" + i).value.trim().toUpperCase();
    if (value) list.push(value);
  }
  return list;
}

async function calculate() {
  if (!state.bytes || !state.model) return;
  clearStatus();
  busy(true);
  try {
    const command = baseCommand("tiebreak");
    command.tiebreak = rankOrder();
    command.check = true;
    const round = parseInt($("norounds").value, 10);
    command.current_round = Number.isInteger(round) && round > 0 ? round : -1;
    const type = $("tournamenttype").value;
    if (type === "p") command.pre_determined = true;
    if (type === "s") command.swiss = true;

    const answer = await callServer(command);
    const result = answer.tiebreakResult || answer.chessjsonResult;
    if (!result) throw new ServerError(0, ["The server did not return a tie-break result."]);
    attachTiebreaks(state.model, result);
    // The server reports the last round of the file; show the round that was asked for
    if (command.current_round > 0) state.model.tbRound = Math.min(command.current_round, state.model.rounds);
    for (const i of [...state.view.openTb]) if (i >= state.model.tiebreaks.length) state.view.openTb.delete(i);
    draw();
  } catch (err) {
    showError(err);
  } finally {
    busy(false);
  }
}

// ---------- Drawing ----------

function standingsTitle(model) {
  const played = model.tbRound || model.rounds;
  if (model.numRounds && played >= model.numRounds) return "Final standings";
  return played ? `Standings after round ${played}` : "Standings";
}

function draw() {
  const model = state.model;
  if (!model) return;
  const info = eventInfo(state.event, model.tournament);
  const dates = [info.startDate, info.endDate].filter(Boolean);
  const meta = [
    info.site,
    dates.length === 2 && dates[0] !== dates[1] ? `${dates[0]} – ${dates[1]}` : dates[0],
    `${model.competitors.length} ${model.isTeam ? "teams" : "players"}`,
    model.numRounds ? `${model.numRounds} rounds` : "",
    state.origin && `Version: ${state.origin.trim().split(" ").pop()}`,  // last word of origin
  ].filter(Boolean);

  $("empty").hidden = true;
  $("report").hidden = false;
  $("eventname").textContent = info.name;
  $("eventmeta").textContent = meta.join(" · ");
  $("standingstitle").textContent = standingsTitle(model);
  $("teamhint").hidden = !model.isTeam;

  const hasTb = model.tiebreaks.length > 0;
  $("checkbox").hidden = !hasTb;
  if (hasTb) {
    const badge = $("checkbadge");
    badge.hidden = model.check === null;
    badge.className = "badge " + (model.check ? "ok" : "diff");
    badge.textContent = model.check ? "Rank is identical to the file" : "Rank differs from the file";
    $("showcalc").checked = state.view.openTb.size === model.tiebreaks.length;
  }
  $("standings").innerHTML = renderTable(model, state.view);
}

// ---------- Events ----------

function onTableClick(event) {
  const view = state.view;
  const model = state.model;
  const sort = event.target.closest("[data-sort]");
  const tb = event.target.closest("[data-tb]");
  const team = event.target.closest("[data-team]");
  if (sort) {
    view.order = sort.dataset.sort;
  } else if (tb) {
    const i = Number(tb.dataset.tb);
    view.openTb.has(i) ? view.openTb.delete(i) : view.openTb.add(i);
  } else if (team) {
    if (team.dataset.team === "all") {
      view.openTeams = view.openTeams.size ? new Set() : new Set(model.competitors.map(c => c.cid));
    } else {
      const cid = Number(team.dataset.team);
      view.openTeams.has(cid) ? view.openTeams.delete(cid) : view.openTeams.add(cid);
    }
  } else {
    return;
  }
  draw();
}

function init() {
  const drop = $("dropzone");
  $("file").addEventListener("change", e => loadFile(e.target.files[0]));
  ["dragenter", "dragover"].forEach(type => drop.addEventListener(type, e => {
    e.preventDefault();
    drop.classList.add("over");
  }));
  ["dragleave", "drop"].forEach(type => drop.addEventListener(type, e => {
    e.preventDefault();
    drop.classList.remove("over");
  }));
  drop.addEventListener("drop", e => loadFile(e.dataTransfer.files[0]));

  $("encoding").addEventListener("change", () => { if (state.bytes) convert(); });
  $("settings").addEventListener("submit", e => { e.preventDefault(); calculate(); });
  $("group").addEventListener("change", e => { setTournament(e.target.value); autoCalculate(); });
  $("standings").addEventListener("click", onTableClick);
  $("showcalc").addEventListener("change", e => {
    state.view.openTb = e.target.checked ? new Set(state.model.tiebreaks.map((_, i) => i)) : new Set();
    draw();
  });
}

init();

// For testing from the console: load a file given as base 64
window.gacruxLoadBase64 = (name, b64) =>
  loadFile(new File([Uint8Array.from(atob(b64), ch => ch.charCodeAt(0))], name));
