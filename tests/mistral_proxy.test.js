'use strict';
// node --test tests/        needs neither a key nor the internet
const assert = require('node:assert');
const http = require('node:http');
const { spawnSync } = require('node:child_process');
const { once } = require('node:events');
const { test, beforeEach, afterEach } = require('node:test');
const { createProxy } = require('../skills/explainer-video/scripts/mistral_proxy.js');

const KEY = 'not-a-real-key';
let mistral, proxy, port, seen, reply, log;

const listen = async server => { server.listen(0, '127.0.0.1'); await once(server, 'listening'); return server.address().port; };

beforeEach(async () => {
  seen = []; log = []; reply = { status: 200, headers: {}, body: '{"audio_data":""}' };
  mistral = http.createServer(async (request, response) => {
    let body = '';
    for await (const part of request) body += part;
    seen.push({ url: request.url, key: request.headers.authorization, body });
    response.writeHead(reply.status, reply.headers).end(reply.body);
  });
  const upstream = `http://127.0.0.1:${await listen(mistral)}`;
  proxy = createProxy({ key: KEY, limit: 10, upstream, log: line => log.push(line) });
  port = await listen(proxy);
});
afterEach(() => { for (const server of [mistral, proxy]) { server.closeAllConnections(); server.close(); } });

/** http.request, because fetch does not allow setting Host and Origin. */
function ask(method, path, body, headers = {}) {
  return new Promise((resolve, reject) => {
    const request = http.request({ host: '127.0.0.1', port, method, path, headers }, async response => {
      let text = '';
      for await (const part of response) text += part;
      resolve({ status: response.statusCode, headers: response.headers, text });
    });
    request.on('error', reject);
    request.end(body && JSON.stringify(body));
  });
}

test('adds the key on the way to Mistral and shows it to nobody', async () => {
  const answer = await ask('POST', '/v1/audio/speech', { input: 'Hello' }, { authorization: 'Bearer something-else' });
  assert.equal(answer.status, 200);
  assert.equal(seen[0].key, `Bearer ${KEY}`);
  assert.equal(JSON.parse(seen[0].body).input, 'Hello');
  assert.ok(!(JSON.stringify(answer) + log.join()).includes(KEY));
});

test('passes on the query of the voice list', async () => {
  await ask('GET', '/v2/audio/voices?page_size=50');
  assert.equal(seen[0].url, '/v2/audio/voices?page_size=50');
});

test('refuses everything except the two requests', async () => {
  for (const [method, path] of [['DELETE', '/v1/audio/voices/1'], ['POST', '/v1/audio/voices'], ['GET', '/v1/models'], ['POST', '/mcp'], ['GET', '/v2/audio/voices/../../v1/models']]) {
    assert.equal((await ask(method, path)).status, 403, path);
  }
  assert.equal(seen.length, 0);
});

test('never sends the key to another host', async () => {
  await ask('GET', '//example.invalid/v2/audio/voices');
  assert.ok(seen.every(request => request.url === '/v2/audio/voices'));
  reply = { status: 302, headers: { location: 'http://example.invalid/' }, body: '' };
  assert.equal((await ask('GET', '/v2/audio/voices')).status, 502);
});

test('refuses web pages', async () => {
  assert.equal((await ask('GET', '/v2/audio/voices', null, { origin: 'https://example.com' })).status, 403);
  assert.equal((await ask('GET', '/v2/audio/voices', null, { host: 'example.com' })).status, 403);
  assert.equal(seen.length, 0);
});

test('stops at the limit, also with parallel requests, and does not count failures', async () => {
  reply.status = 500;
  await ask('POST', '/v1/audio/speech', { input: '12345678' });
  reply.status = 200;
  const answers = await Promise.all([1, 2].map(() => ask('POST', '/v1/audio/speech', { input: '12345678' })));
  assert.deepEqual(answers.map(a => a.status).sort(), [200, 403]);
  assert.match(answers.find(a => a.status === 403).text, /limit of 10 characters/);
});

test('passes on errors and waiting times of Mistral', async () => {
  reply = { status: 429, headers: { 'retry-after': '3' }, body: '{"message":"busy"}' };
  const answer = await ask('POST', '/v1/audio/speech', { input: 'Hello' });
  assert.deepEqual([answer.status, answer.headers['retry-after'], answer.text], [429, '3', '{"message":"busy"}']);
});

test('a key on the command line is refused', () => {
  const run = spawnSync(process.execPath, [require.resolve('../skills/explainer-video/scripts/mistral_proxy.js'), KEY], { encoding: 'utf8' });
  assert.equal(run.status, 1);
  assert.match(run.stderr, /Never put it on the command line/);
  assert.ok(!run.stderr.includes(KEY));
});
