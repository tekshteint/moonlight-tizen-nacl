import { copyFileSync, cpSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { transformSync } from '@babel/core';
import { parse } from 'acorn';
import { JSDOM } from 'jsdom';

const root = fileURLToPath(new URL('..', import.meta.url));
const jsRoot = 'static/js';
const replacementScripts = [
  'platform.js', 'messages.js', 'common.js', 'index.js',
  'navigation.js', 'utils.js', 'controllers.js'
];
const scriptOrder = [
  'platform.js', 'jquery-2.2.0.min.js', 'material.min.js', 'messages.js',
  'common.js', 'index.js', 'navigation.js', 'utils.js', 'controllers.js',
  'mdns-browser/dns.js', 'mdns-browser/main.js'
];

export function validateFrontend(stage) {
  const html = readFileSync(join(stage, 'index.html'), 'utf8');
  const { window } = new JSDOM(html);
  try {
    const scripts = [...window.document.scripts];
    assert.deepEqual(scripts.map(script => script.getAttribute('src')),
      scriptOrder.map(script => `${jsRoot}/${script}`), 'Classic script paths or order changed');
    for (const script of scripts) {
      const src = script.getAttribute('src');
      const vendor = src.endsWith('.min.js');
      assert.equal(script.hasAttribute('defer'), vendor, `Unexpected defer attribute on ${src}`);
      assert(!script.hasAttribute('async'), `Unexpected async attribute on ${src}`);
      assert(['', 'text/javascript'].includes(script.type), `Unexpected script type on ${src}`);
      const source = readFileSync(join(stage, src), 'utf8');
      try {
        parse(source, { ecmaVersion: 5, sourceType: 'script' });
      } catch (error) {
        throw new Error(`${src} failed ES5 parsing: ${error.message}`, { cause: error });
      }
    }
  } finally {
    window.close();
  }
}

export function buildFrontend(stage, { overlay = false } = {}) {
  if (!overlay) mkdirSync(stage, { recursive: true });
  stage = realpathSync(stage);
  assert(stage !== realpathSync(root), 'Build output must be separate from source');
  if (!overlay) {
    copyFileSync(join(root, 'index.html'), join(stage, 'index.html'));
    cpSync(join(root, 'static'), join(stage, 'static'), {
      recursive: true,
      filter: source => basename(source) !== '.DS_Store'
    });
  }

  const destination = join(stage, jsRoot);
  const sourceDirectory = realpathSync(join(root, jsRoot));
  assert.equal(realpathSync(destination), destination, 'Refusing to replace a linked script directory');
  for (const script of replacementScripts) {
    const input = join(sourceDirectory, script);
    const output = join(destination, script);
    assert.equal(realpathSync(output), output, 'Refusing to replace a linked script');
    const result = transformSync(readFileSync(input, 'utf8'), {
      filename: input,
      configFile: join(root, 'babel.config.cjs'),
      babelrc: false,
      sourceMaps: false
    });
    writeFileSync(output, result.code + '\n');
  }
  validateFrontend(stage);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const source = args[0] === '--source';
  assert(source ? args.length === 2 : args.length <= 1,
    'Usage: node scripts/build-frontend.mjs [[--source] staging-directory]');
  const stage = args[source ? 1 : 0];
  const output = stage ? resolve(stage) : join(root, 'dist/frontend');
  buildFrontend(output, { overlay: Boolean(stage) && !source });
  console.log(`Verified ES5 classic scripts in ${output}`);
}
