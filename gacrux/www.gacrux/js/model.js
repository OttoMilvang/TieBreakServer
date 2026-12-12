// Turns a chess event (JSON from chessserver) into the model the page draws.
// No page state here: every function takes what it needs and returns a value.

function indexById(list) {
  const map = new Map();
  for (const elem of list || []) map.set(elem.id, elem);
  return map;
}

function cidOf(side) {
  return side && side.cid ? side.cid : 0;
}

function resultOf(side) {
  return side ? side.result : undefined;
}

function reverseResult(result) {
  if (result === "W") return "L";
  if (result === "L") return "W";
  return result;
}

function profileName(profile) {
  if (!profile) return "";
  const name = [profile.firstName, profile.lastName].filter(Boolean).join(" ").trim();
  return name || profile.fideName || "";
}

// The rank order stored in the file (new format: format.rankOrder, old: rankOrder)
export function rankOrderOf(tournament) {
  return (tournament.format && tournament.format.rankOrder) || tournament.rankOrder || [];
}

// Name, site and dates of the event, as far as the file gives them
export function eventInfo(event, tournament) {
  const info = event.eventInfo || {};
  const schedule = (tournament && tournament.schedule) || [];
  const first = schedule.find(s => s.roundNo === 0) || schedule[0] || {};
  const regulations = event.regulations || {};
  return {
    name: info.fullName || event.fullName || event.name || (tournament && tournament.fullName) || "Tournament",
    site: info.site || first.site || "",
    startDate: regulations.startDate || first.startDate || "",
    endDate: regulations.endDate || first.endDate || "",
  };
}

export function tournamentName(tournament) {
  return tournament.fullName || tournament.name || "Tournament " + tournament.tournamentNo;
}

export function buildModel(event, tournamentNo) {
  const tournaments = event.tournaments || [];
  const tournament = tournaments.find(t => t.tournamentNo == tournamentNo) || tournaments[0];
  if (!tournament) throw new Error("The file contains no tournament.");

  const format = tournament.format || {};
  const isTeam = !!format.teamTournament;
  const profiles = indexById(event.profiles);
  const teams = indexById(event.teams);

  // Individual players: name per cid (in a team tournament the board players)
  const playerName = new Map();
  const teamOfPlayer = new Map();

  const competitors = (tournament.competitors || []).map(c => {
    let name = "";
    if (c.profileId !== undefined) name = profileName(profiles.get(c.profileId));
    if (c.teamId !== undefined && isTeam) name = (teams.get(c.teamId) || {}).teamName || name;
    if (isTeam) {
      for (const p of c.cplayers || []) {
        playerName.set(p.cid, profileName(profiles.get(p.profileId)));
        teamOfPlayer.set(p.cid, c.cid);
      }
    } else {
      playerName.set(c.cid, name);
    }
    return {
      cid: c.cid,
      rank: c.rank,
      name: name,
      rating: c.rating,
      matchPoints: c.matchPoints,
      gamePoints: c.gamePoints,
      results: {},   // round -> { color, opponent, result, played, games }
      tb: null,      // set by attachTiebreaks
    };
  });
  const byCid = new Map(competitors.map(c => [c.cid, c]));

  // Results per round, seen from each side
  let lastRound = 0;
  const pairs = (isTeam ? tournament.matchList : tournament.gameList) || [];
  for (const g of pairs) {
    const white = cidOf(g.white);
    const black = cidOf(g.black);
    const wres = resultOf(g.white);
    let bres = resultOf(g.black);
    if (bres === undefined) bres = reverseResult(wres);
    lastRound = Math.max(lastRound, g.round);
    if (byCid.has(white)) {
      byCid.get(white).results[g.round] = { color: "W", opponent: black, result: wres, played: g.played, games: [] };
    }
    if (byCid.has(black)) {
      byCid.get(black).results[g.round] = { color: "B", opponent: white, result: bres, played: g.played, games: [] };
    }
  }

  // Team tournaments: the board games of each team in each round
  let teamSize = format.teamSize || 0;
  if (isTeam) {
    for (const g of tournament.gameList || []) {
      const sides = [
        { player: cidOf(g.white), opponent: cidOf(g.black), result: resultOf(g.white), color: "W" },
        { player: cidOf(g.black), opponent: cidOf(g.white), result: resultOf(g.black), color: "B" },
      ];
      if (sides[1].result === undefined) sides[1].result = reverseResult(sides[0].result);
      teamSize = Math.max(teamSize, g.board || 0);
      for (const s of sides) {
        const team = byCid.get(teamOfPlayer.get(s.player));
        if (!team) continue;
        if (!team.results[g.round]) {
          team.results[g.round] = { color: "", opponent: 0, result: undefined, played: false, games: [] };
        }
        team.results[g.round].games.push({
          board: g.board,
          color: s.color,
          result: s.result,
          played: g.played,
          player: s.player,
          opponent: s.opponent,
        });
      }
    }
  }

  return {
    event,
    tournament,
    tournamentNo: tournament.tournamentNo,
    isTeam,
    teamSize,
    rounds: Math.max(tournament.currentRound || 0, lastRound),
    numRounds: format.numRounds || 0,
    competitors,
    byCid,
    playerName,
    tiebreaks: [],   // set by attachTiebreaks
    tbRound: null,
    check: null,
  };
}

// Add the answer from the tiebreak service to the model
export function attachTiebreaks(model, result) {
  model.tiebreaks = [...(result.tiebreaks || [])].sort((a, b) => a.order - b.order);
  model.tbRound = result.round || null;
  model.check = result.check === undefined ? null : result.check !== false;
  for (const c of model.competitors) c.tb = null;
  for (const r of result.competitors || []) {
    const c = model.byCid.get(r.cid);
    if (!c) continue;
    c.tb = {
      rank: r.rank,
      scores: r.tiebreakScore || [],
      details: r.tiebreakDetails || [],
      boardPoints: r.boardPoints || {},
    };
  }
  return model;
}
