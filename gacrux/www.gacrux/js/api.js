// Talks to chessserver: one JSON request, one JSON answer.

const ENDPOINT = "/chessserver/chessserver.py";
// On the public web server (www.gacrux.no):
// const ENDPOINT = "/restapi/chessserver67.php";

export class ServerError extends Error {
  constructor(code, messages) {
    super(messages.join("\n") || "Error " + code);
    this.code = code;
    this.messages = messages;
  }
}

// Send a command to chessserver. Returns the answer when the status code is
// 0, 1 or 2 (2 and below are results), and throws ServerError otherwise.
export async function callServer(command) {
  const request = {
    filetype: command.service + " request",
    version: "1.0",
    origin: location.pathname.split("/").pop() || "gacrux",
    published: new Date().toISOString().replace("T", " ").slice(0, 19),
    command: command,
  };
  let response;
  try {
    response = await fetch(ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json; charset=utf-8" },
      body: JSON.stringify(request),
    });
  } catch (err) {
    throw new ServerError(0, ["Could not reach the server: " + err.message]);
  }
  let answer;
  try {
    answer = await response.json();
  } catch (err) {
    throw new ServerError(response.status, ["The server sent an answer that is not JSON (HTTP " + response.status + ")."]);
  }
  const status = answer.status || { code: response.ok ? 0 : response.status, error: [] };
  if (status.code > 2) {
    throw new ServerError(status.code, status.error || []);
  }
  return answer;
}

// Base 64 of the raw bytes of a file, so the server decodes the character set.
export function bytesToBase64(bytes) {
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

// "utf-8" if the bytes are valid UTF-8 with at least one non-ASCII character, else "latin1".
export function detectEncoding(bytes) {
  if (!bytes.some(b => b > 0x7f)) return "latin1";
  try {
    new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    return "utf-8";
  } catch {
    return "latin1";
  }
}
