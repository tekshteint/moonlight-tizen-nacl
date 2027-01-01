import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';
import { runInContext } from 'node:vm';
import { IDBFactory } from 'fake-indexeddb';
import { JSDOM, VirtualConsole } from 'jsdom';
import { buildFrontend } from '../scripts/build-frontend.mjs';

const stage = mkdtempSync(join(tmpdir(), 'moonlight-frontend-test-'));
after(() => rmSync(stage, { recursive: true }));
buildFrontend(stage);
const html = readFileSync(join(stage, 'index.html'), 'utf8');

async function openApp(t, { indexedDB = new IDBFactory(), failRpc } = {}) {
  const browserErrors = [];
  const virtualConsole = new VirtualConsole();
  virtualConsole.on('jsdomError', error => browserErrors.push(error));
  const dom = new JSDOM(html, {
    url: 'https://moonlight.test/',
    runScripts: 'outside-only',
    virtualConsole
  });
  const { window } = dom;
  t.after(() => {
    if (window.db) window.db.close();
    window.close();
    assert.deepEqual(browserErrors, []);
  });
  Object.defineProperty(window, 'indexedDB', { get: () => indexedDB });
  Object.defineProperty(window.navigator.mimeTypes, 'application/x-nacl', { value: {} });
  window.tizen = {
    tvinputdevice: {
      registerKey(key) {
        if (key === 'Source') throw new window.DOMException('Unsupported', 'NotSupportedError');
      }
    }
  };
  window.chrome = {}; // A browser can expose chrome without packaged-app sockets.

  for (const script of window.document.scripts) {
    runInContext(readFileSync(join(stage, script.getAttribute('src')), 'utf8'),
      dom.getInternalVMContext(), { filename: script.getAttribute('src') });
  }
  window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  window.HTMLDialogElement.prototype.close = function () { this.open = false; };
  window.NvHTTP.prototype.pollServer = function () {};
  await new Promise(resolve => window.addEventListener('load', resolve, { once: true }));

  for (const name of ['attachListeners', 'moduleDidLoad', 'NvHTTP', 'sendMessage',
    'handleMessage', 'remoteControllerHandler']) {
    assert.equal(typeof window[name], 'function', name);
  }
  for (const name of ['Navigation', 'Views', 'Controller', 'common']) {
    assert.equal(typeof window[name], 'object', name);
  }

  const plugin = window.document.querySelector('#nacl_module');
  assert(plugin, 'DOMContentLoaded should create a NaCl embed');
  const calls = [];
  plugin.postMessage = data => {
    calls.push(data);
    const response = data.method === 'makeCert' ? { cert: 'test-cert', privateKey: 'test-key' } : 0;
    plugin.dispatchEvent(new window.MessageEvent('message', {
      data: { callbackId: data.callbackId, type: data.method === failRpc ? 'reject' : 'resolve', ret: response }
    }));
  };
  plugin.dispatchEvent(new window.Event('load'));
  plugin.dispatchEvent(new window.Event('load'));
  assert.equal(window.common.naclModule, plugin);
  assert.equal(window.indexedDB, indexedDB);
  return { window, calls };
}

async function waitFor(check, message) {
  for (let attempt = 0; attempt < 100; attempt++) {
    if (check()) return;
    await delay(10);
  }
  assert.fail(message);
}

test('native startup runs once and reuses the IndexedDB certificate after relaunch', async t => {
  const indexedDB = new IDBFactory();
  const first = await openApp(t, { indexedDB });
  await waitFor(() => first.window.document.querySelector('#naclSpinner').style.display === 'none',
    'first launch should reach the Hosts view');
  assert.deepEqual(first.calls.map(call => call.method), ['makeCert', 'httpInit']);
  await new Promise(resolve => first.window.storeData('test-setting', 42, resolve));
  await new Promise(resolve => first.window.storeData('hosts', {
    fixture: {
      serverUid: 'fixture',
      hostname: 'Saved Host',
      address: 'host.example.invalid',
      userEnteredAddress: 'host.example.invalid'
    }
  }, resolve));

  const second = await openApp(t, { indexedDB });
  await waitFor(() => second.window.document.querySelector('#naclSpinner').style.display === 'none',
    'second launch should reach the Hosts view');
  assert.deepEqual(second.calls.map(call => call.method), ['httpInit']);
  assert.deepEqual(Array.from(second.calls[0].params).slice(0, 2), ['test-cert', 'test-key']);
  const setting = await new Promise(resolve => second.window.getData('test-setting', resolve));
  assert.equal(setting['test-setting'], 42);
  assert.equal(second.window.document.querySelector('#hostgrid-fixture').textContent, 'Saved Host');
});

test('native certificate failure shows an actionable startup status and stops before HTTP initialization', async t => {
  const { window, calls } = await openApp(t, { failRpc: 'makeCert' });
  await waitFor(() => /certificate/i.test(window.document.querySelector('#naclSpinnerMessage').textContent),
    'certificate failure should appear in startup status');
  assert.deepEqual(calls.map(call => call.method), ['makeCert']);
});

test('native HTTP failure is visible and keeps startup from entering the Hosts view', async t => {
  const { window, calls } = await openApp(t, { failRpc: 'httpInit' });
  await waitFor(() => /native HTTP client/i.test(window.document.querySelector('#naclSpinnerMessage').textContent),
    'HTTP initialization failure should appear in startup status');
  assert.deepEqual(calls.map(call => call.method), ['makeCert', 'httpInit']);
  assert.notEqual(window.document.querySelector('#naclSpinner').style.display, 'none');
});

test('missing IndexedDB stops startup before the first native RPC', async t => {
  const { window, calls } = await openApp(t, { indexedDB: null });
  assert.match(window.document.querySelector('#naclSpinnerMessage').textContent, /IndexedDB/);
  assert.deepEqual(calls, []);
});

test('Add Host accepts mouse and Samsung remote input without accumulating click handlers', async t => {
  const { window } = await openApp(t);
  const { document } = window;
  await waitFor(() => document.querySelector('#naclSpinner').style.display === 'none',
    'startup should enable host navigation');
  const dialog = document.querySelector('#addHostDialog');
  const host = 'host.example.invalid';
  const lookups = [];
  window.NvHTTP.prototype.refreshServerInfoAtAddress = function (address) {
    lookups.push(address);
    return window.Promise.resolve(true);
  };
  const pairRequests = [];
  window.pairTo = candidate => pairRequests.push(candidate);

  document.querySelector('#addHostCell').click();
  assert(dialog.open);
  document.querySelector('#cancelAddHost').click();
  assert(!dialog.open);
  assert.equal(lookups.length, 0);

  window.dispatchEvent(new window.MouseEvent('mousemove'));
  const press = keyCode => document.activeElement.dispatchEvent(
    new window.KeyboardEvent('keydown', { keyCode, bubbles: true, cancelable: true })
  );
  press(13); // Focus remote navigation after mouse input.
  press(13);
  assert(dialog.open);
  const input = document.querySelector('#dialogInputHost');
  assert.equal(document.activeElement, input);
  input.value = host;
  document.querySelector('#continueAddHost').click();
  await waitFor(() => pairRequests.length === 1, 'Continue should reach the pairing path');
  assert.deepEqual(lookups, [host]);
  assert(!dialog.open);

  press(13);
  assert(dialog.open);
  press(10009);
  assert(!dialog.open);
  assert(press(447), 'Volume Up should retain the platform default');
  window.isInGame = true;
  assert(press(37), 'Left should retain its default during a stream');
});

test('host XML and typed-array input keys work without newer collection and string methods', async t => {
  const { window } = await openApp(t);
  await waitFor(() => window.document.querySelector('#naclSpinner').style.display === 'none',
    'startup should finish');
  window.Array.from = undefined;
  window.Array.prototype.includes = undefined;
  window.String.prototype.endsWith = undefined;
  window.crypto.getRandomValues = bytes => {
    for (let i = 0; i < bytes.length; i++) bytes[i] = i;
    return bytes;
  };
  assert.equal(window.generateRemoteInputKey(), '000102030405060708090a0b0c0d0e0f');

  const host = new window.NvHTTP('host.example.invalid', 'client');
  const mode = '<DisplayMode><Width>1280</Width><Height>720</Height><RefreshRate>60</RefreshRate></DisplayMode>';
  const serverInfo = state => `<root status_code="200"><uniqueid>test</uniqueid><hostname>Fixture</hostname>
    <currentgame>5</currentgame><state>${state}</state>${mode}${mode}</root>`;
  assert(host._parseServerInfo(serverInfo('SUNSHINE_SERVER_BUSY')));
  assert.equal(host.hostname, 'Fixture');
  assert.equal(host.currentGame, 5);
  assert.deepEqual(Array.from(host.supportedDisplayModes['720:1280']), [60]);
  assert(host._parseServerInfo(serverInfo('SUNSHINE_SERVER_FREE')));
  assert.equal(host.currentGame, 0);
});
