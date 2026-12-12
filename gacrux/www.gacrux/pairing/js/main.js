// Pairing checker: wires the static page in pairing.html to chessserver.

import { callServer, bytesToBase64, detectEncoding, ServerError } from "../../js/api.js";
import { buildModel, eventInfo, tournamentName } from "../../js/model.js";
import { $, esc, showStatus, clearStatus, showError, setupFileInput } from "../../js/util.js";
import { renderRoundSummary, renderRoundBody, roundStatus } from "./render.js";

const VARIANTS = {
  berger: [["", "Single round robin"], ["double", "Double round robin"]],
  fideteam: [["", "Standard"], ["typea", "Type A"], ["typeb", "Type B"], ["nocolor", "No colour"]],
};

const state = {
  filename: null,
  bytes: null,     // the file as uploaded
  event: null,     // event from the convert service
  origin: "",      // "origin" in the answer from chessserver (convert)
  model: null,
  answer: null,    // { mode, round, exchanged, results: [...] }
};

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

function busy(on, text) {
  const button = $("run");
  button.classList.toggle("busy", on);
  button.disabled = on || !state.model;
  button.textContent = on ? text : runLabel();
}

async function convert() {
  clearStatus();
  busy(true, "Reading…");
  try {
    const answer = await callServer(baseCommand("convert"));
    if (!answer.event) throw new ServerError(answer.status ? answer.status.code : 0, ["The server did not return a tournament."]);
    state.event = answer.event;
    state.origin = answer.origin || "";
    const first = (state.event.tournaments || [])[0];
    setTournament(first ? first.tournamentNo : 1);
    const notes = (answer.status && answer.status.error) || [];
    if (notes.length) showStatus("info", "Notes from reading the file", notes);
  } catch (err) {
    showError(err);
  } finally {
    busy(false);
  }
}

function setTournament(tournamentNo) {
  state.model = buildModel(state.event, tournamentNo);
  state.answer = null;
  fillGroups();
  fillRounds();
  showFileMethod();
  drawHead();
  drawResults();
}

function fillGroups() {
  const tournaments = state.event.tournaments || [];
  $("groupbox").hidden = tournaments.length < 2;
  $("group").innerHTML = tournaments.map(t =>
    `<option value="${esc(t.tournamentNo)}" ${t.tournamentNo == state.model.tournamentNo ? "selected" : ""}>${esc(tournamentName(t))}</option>`
  ).join("");
}

// All rounds, each played round, and the next round if there is one
function fillRounds() {
  const played = state.model.rounds;
  const total = state.model.numRounds;
  const options = [];
  if (played > 0) {
    options.push(`<option value="all">All rounds${played > 1 ? ` (1–${played})` : ""}</option>`);
    for (let r = 1; r <= played; r++) options.push(`<option value="${r}">Round ${r}</option>`);
  }
  if (!total || played < total) {
    options.push(`<option value="next">Next round (${played + 1})</option>`);
  }
  const select = $("round");
  select.innerHTML = options.join("");
  select.disabled = false;
  select.value = played > 0 ? "all" : "next";
  onRoundChange();
}

function pairingSystemOf(tournament) {
  const format = tournament.format || {};
  const value = format.pairingSystem || tournament.pairingSystem;
  if (!value) return "";
  return Array.isArray(value) ? value.join("-") : String(value);
}

function showFileMethod() {
  const text = pairingSystemOf(state.model.tournament);
  const hint = $("filemethod");
  hint.hidden = !text || $("method").value !== "";
  hint.textContent = text ? `The file says: ${text}` : "";
}

// ---------- Settings ----------

function roundChoice() {
  const value = $("round").value;
  if (value === "next") return { mode: "pair", round: state.model.rounds + 1 };
  if (value === "all") return { mode: "check", round: -1 };
  return { mode: "check", round: Number(value) };
}

function runLabel() {
  return state.model && roundChoice().mode === "pair" ? "Pair round" : "Check pairing";
}

function onRoundChange() {
  const choice = roundChoice();
  $("exchangebox").hidden = !(choice.mode === "check" && choice.round > 0);
  $("unpairedbox").hidden = choice.mode !== "pair";
  $("run").textContent = runLabel();
}

function onMethodChange() {
  const variants = VARIANTS[$("method").value];
  $("variantbox").hidden = !variants;
  $("variant").innerHTML = (variants || []).map(([value, label]) => `<option value="${value}">${label}</option>`).join("");
  showFileMethod();
}

function splitList(text) {
  return text.split(/[\s,;]+/).filter(Boolean);
}

// The command for the pairing service, or throws with a message for the user
function pairingCommand() {
  const choice = roundChoice();
  const command = baseCommand("pairing");
  command.check = 1;
  command.pairing = 1;
  command.analysis = choice.mode === "check" ? 1 : 0;
  command.current_round = choice.round;

  const method = $("method").value;
  if (method) {
    const variant = $("variant").value;
    command.method = [variant ? method + "-" + variant : method];
  }
  if ($("topcolor").value) command.top_color = $("topcolor").value;
  const maxmeets = parseInt($("maxmeets").value, 10);
  if (Number.isInteger(maxmeets) && maxmeets > 0) command.maxmeets = String(maxmeets);

  if (!$("exchangebox").hidden) {
    const pairs = splitList($("exchange").value);
    const bad = pairs.filter(p => !/^\d+-\d+$/.test(p));
    if (bad.length) throw new Error(`Test pairs must be written as a-b, e.g. 44-58. Not understood: ${bad.join(", ")}`);
    if (pairs.length) command.exchange = pairs;
  }
  if (!$("unpairedbox").hidden) {
    const list = splitList($("unpaired").value);
    const bad = list.filter(u => !/^\d+$/.test(u));
    if (bad.length) throw new Error(`Players not to be paired must be start numbers. Not understood: ${bad.join(", ")}`);
    if (list.length) command.unpaired = list;
  }
  return { command, choice };
}

async function run() {
  if (!state.model) return;
  clearStatus();
  let request;
  try {
    request = pairingCommand();
  } catch (err) {
    showStatus("error", "Check the settings", [err.message]);
    return;
  }
  busy(true, request.choice.mode === "pair" ? "Pairing…" : "Checking…");
  try {
    const answer = await callServer(request.command);
    const result = answer.pairingResult;
    if (!result || !Array.isArray(result.roundpairing)) {
      throw new ServerError(answer.status ? answer.status.code : 0, ["The server did not return a pairing result."]);
    }
    state.answer = {
      mode: request.choice.mode,
      round: request.choice.round,
      exchanged: !!request.command.exchange,
      results: result.roundpairing,
    };
    drawResults();
  } catch (err) {
    if (err && err.code === 506) {
      // Size limit of the online pairing checker (only on a public web server)
      showStatus("error", "Limit for the online pairing checker reached", err.messages);
    } else {
      showError(err);
    }
  } finally {
    busy(false);
  }
}

// ---------- Drawing ----------

function drawHead() {
  const model = state.model;
  const info = eventInfo(state.event, model.tournament);
  const dates = [info.startDate, info.endDate].filter(Boolean);
  const meta = [
    info.site,
    dates.length === 2 && dates[0] !== dates[1] ? `${dates[0]} – ${dates[1]}` : dates[0],
    `${model.competitors.length} ${model.isTeam ? "teams" : "players"}`,
    model.numRounds ? `${model.rounds} of ${model.numRounds} rounds played` : `${model.rounds} rounds played`,
    state.origin && `Version: ${state.origin.trim().split(" ").pop()}`,  // last word of origin
  ].filter(Boolean);
  $("empty").hidden = true;
  $("report").hidden = false;
  $("eventname").textContent = info.name;
  $("eventmeta").textContent = meta.join(" · ");
}

function resultTitle(answer) {
  if (answer.mode === "pair") return `Pairing of round ${answer.round}`;
  const extra = answer.exchanged ? ", with test pairs" : "";
  if (answer.round > 0) return `Pairing check, round ${answer.round}${extra}`;
  const n = answer.results.length;
  return n > 1 ? `Pairing check, rounds 1–${n}` : "Pairing check";
}

function drawResults() {
  const answer = state.answer;
  const box = $("rounds");
  $("readyhint").hidden = !!answer;
  $("summarybox").hidden = !answer;
  if (!answer) {
    $("resulttitle").textContent = "Rounds";
    box.innerHTML = "";
    return;
  }
  const ctx = { model: state.model, mode: answer.mode };
  $("resulttitle").textContent = resultTitle(answer);

  const summary = $("summary");
  if (answer.mode === "pair") {
    const s = roundStatus(ctx, answer.results[0] || {});
    summary.className = "badge " + s.cls;
    summary.textContent = s.label;
  } else {
    const ok = answer.results.filter(r => r.check).length;
    const n = answer.results.length;
    summary.className = "badge " + (ok === n ? "ok" : "diff");
    summary.textContent = ok === n ? (n === 1 ? "Pairing is correct" : `All ${n} rounds are correct`) : `${ok} of ${n} rounds are correct`;
  }

  // One card per round; the body is drawn when the card is opened
  const single = answer.results.length === 1;
  box.innerHTML = answer.results.map((r, i) =>
    `<details class="round" data-index="${i}">${renderRoundSummary(ctx, r)}</details>`).join("");
  for (const card of box.querySelectorAll("details.round")) {
    card.addEventListener("toggle", () => {
      if (card.open && !card.dataset.drawn) {
        card.insertAdjacentHTML("beforeend", renderRoundBody(ctx, answer.results[Number(card.dataset.index)]));
        card.dataset.drawn = "1";
      }
      updateToggleAll();
    });
    if (single) card.open = true;
  }
  updateToggleAll();
}

function updateToggleAll() {
  const cards = [...$("rounds").querySelectorAll("details.round")];
  const button = $("toggleall");
  button.hidden = cards.length < 2;
  button.textContent = cards.length && cards.every(c => c.open) ? "Close all" : "Open all";
}

function toggleAll() {
  const cards = [...$("rounds").querySelectorAll("details.round")];
  const open = !cards.every(c => c.open);
  for (const c of cards) c.open = open;
}

// ---------- Events ----------

function init() {
  setupFileInput(loadFile);
  $("encoding").addEventListener("change", () => { if (state.bytes) convert(); });
  $("group").addEventListener("change", e => setTournament(e.target.value));
  $("method").addEventListener("change", onMethodChange);
  $("round").addEventListener("change", onRoundChange);
  $("settings").addEventListener("submit", e => { e.preventDefault(); run(); });
  $("toggleall").addEventListener("click", toggleAll);
}

init();

// For testing from the console: load a file given as base 64
window.gacruxLoadBase64 = (name, b64) =>
  loadFile(new File([Uint8Array.from(atob(b64), ch => ch.charCodeAt(0))], name));
