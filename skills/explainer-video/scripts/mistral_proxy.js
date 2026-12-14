#!/usr/bin/env node
'use strict';
/* Keeps the Mistral API key away from Claude. Start it yourself in your own terminal, not through Claude:

     node mistral_proxy.js [--port 8377] [--limit 50000]

   It asks for the key without showing it, keeps it in memory only, and forgets it when you stop it with Ctrl+C.
   Programs on this computer can then list voices and generate speech, up to the limit of characters, and nothing
   else. They never see the key. No dependencies. */

const http = require('node:http');
const inspector = require('node:inspector');

const MISTRAL = 'https://api.mistral.ai';
const ALLOWED = new Set(['GET /v2/audio/voices', 'POST /v1/audio/speech']);
const MAX_BODY = 30 * 1024 * 1024;       // a reference recording is sent along as text
const DOLLARS_PER_CHARACTER = 13 / 1e6;  // checked 2026-12-14

class Refused extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

/** The server. `key` stays inside this function: it is not logged, not returned and not stored. */
function createProxy({ key, limit, upstream = MISTRAL, log = () => {} }) {
  let left = limit;

  async function forward(request) {
    const { port } = request.socket.address();
    // Web pages can reach localhost too. They send an Origin, or a foreign Host after a DNS trick.
    if (request.headers.origin || ![`127.0.0.1:${port}`, `localhost:${port}`].includes(request.headers.host)) {
      throw new Refused(403, 'Only local programs may use this proxy');
    }
    const { pathname, search } = new URL(request.url, 'http://localhost');
    if (!ALLOWED.has(`${request.method} ${pathname}`)) throw new Refused(403, 'This proxy only lists voices and generates speech');

    let body, characters = 0;
    if (request.method === 'POST') {
      body = await read(request);
      characters = countCharacters(body);
      if (characters > left) throw new Refused(403, `The limit of ${limit} characters is used up (${left} left). The user can restart the proxy with a higher --limit.`);
      left -= characters;                // before sending, so parallel requests cannot pass the limit together
    }
    let answer;
    try {
      answer = await fetch(upstream + pathname + search, {
        method: request.method, body, redirect: 'error',   // a redirect would carry the key to another address
        headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json', 'user-agent': 'explainer-video-skill' },
      });
    } catch (error) {
      left += characters;
      throw new Refused(502, `Mistral cannot be reached: ${error.cause?.code ?? error.message}`);
    }
    if (!answer.ok) left += characters;
    const headers = { 'content-type': answer.headers.get('content-type') ?? 'application/json' };
    if (answer.headers.has('retry-after')) headers['retry-after'] = answer.headers.get('retry-after');
    log(`${request.method} ${pathname}  ${answer.status}` + (characters ? `  ${characters} characters, ${left} left` : ''));
    return { status: answer.status, headers, data: Buffer.from(await answer.arrayBuffer()) };
  }

  return http.createServer((request, response) => {
    forward(request).catch(error => {
      log(`${request.method} refused: ${error.message}`);
      return { status: error.status ?? 500, headers: { 'content-type': 'application/json' }, data: JSON.stringify({ message: error.message }) };
    }).then(({ status, headers, data }) => response.writeHead(status, headers).end(data));
  });
}

async function read(request) {
  const parts = [];
  let size = 0;
  for await (const part of request) {
    size += part.length;
    if (size > MAX_BODY) throw new Refused(413, 'The request is too large');
    parts.push(part);
  }
  return Buffer.concat(parts);
}

function countCharacters(body) {
  let input;
  try { input = JSON.parse(body).input; } catch { /* reported below */ }
  if (typeof input !== 'string' || !input) throw new Refused(400, 'The request has no "input" text');
  return [...input].length;
}

/** Reads the key without showing it, or the first line of a pipe: pass show mistral | node mistral_proxy.js */
function askForKey() {
  const { stdin, stdout } = process;
  return new Promise((resolve, reject) => {
    let text = '';
    stdin.setEncoding('utf8');
    if (stdin.isTTY) {
      stdout.write('Mistral API key (stays hidden): ');
      stdin.setRawMode(true);
    }
    const finish = () => {
      stdin.off('data', take);
      if (stdin.isTTY) { stdin.setRawMode(false); stdout.write('\n'); }
      stdin.pause();
      resolve(text.trim());
    };
    const take = chunk => {
      for (const c of chunk) {
        if (c === '\r' || c === '\n') return finish();
        if (c === '\u0003' || c === '\u0004') { if (stdin.isTTY) stdin.setRawMode(false); return reject(new Error('Cancelled')); }
        text = c === '\u007f' || c === '\b' ? text.slice(0, -1) : c >= ' ' ? text + c : text;
      }
    };
    stdin.on('data', take);
    stdin.on('end', finish);
  });
}

function options(args) {
  const result = { port: 8377, limit: 50000 };
  for (let i = 0; i < args.length; i += 2) {
    const name = args[i].replace(/^--/, ''), value = Number(args[i + 1]);
    if (!(name in result) || !args[i].startsWith('--') || !Number.isInteger(value) || value < 1) {
      throw new Error('Usage: node mistral_proxy.js [--port 8377] [--limit 50000]\nThe key is asked for. Never put it on the command line: other programs can read it there.');
    }
    result[name] = value;
  }
  return result;
}

async function main() {
  const { port, limit } = options(process.argv.slice(2));
  // A debugger could read the key from memory. Node opens one on this signal unless somebody handles it.
  process.on('SIGUSR1', () => {});
  if (inspector.url()) throw new Error('A debugger is attached, so the key would not be safe. Start without --inspect and NODE_OPTIONS.');
  if (process.env.NODE_TLS_REJECT_UNAUTHORIZED === '0') throw new Error('NODE_TLS_REJECT_UNAUTHORIZED=0 switches off the protection of the connection. Remove it first.');

  const key = await askForKey();
  if (!/^[\x21-\x7e]{16,}$/.test(key)) throw new Error('That does not look like an API key');
  const test = await fetch(`${MISTRAL}/v2/audio/voices?page_size=1`, { redirect: 'error', headers: { authorization: `Bearer ${key}` } });
  if (!test.ok) throw new Error(`Mistral does not accept the key (${test.status})`);

  const server = createProxy({ key, limit, log: line => console.log(`${new Date().toLocaleTimeString()}  ${line}`) });
  server.on('error', error => fail(error.code === 'EADDRINUSE' ? new Error(`Port ${port} is taken. Is the proxy already running?`) : error));
  server.listen(port, '127.0.0.1', () => console.log(
    `Key accepted. Listening on http://127.0.0.1:${port}, only for this computer.\n` +
    `Limit: ${limit} characters, about $${(limit * DOLLARS_PER_CHARACTER).toFixed(2)}. Stop with Ctrl+C, the key is then forgotten.`));
}

function fail(error) {
  console.error(error.cause?.code ? `Mistral cannot be reached: ${error.cause.code}` : error.message);
  process.exit(1);
}

module.exports = { createProxy };
if (require.main === module) main().catch(fail);
