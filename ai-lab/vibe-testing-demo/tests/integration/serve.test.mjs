import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import http from 'node:http';
import { once } from 'node:events';
import { after, before, test } from 'node:test';

import { MUTANTS } from '../../scripts/mutants.mjs';

let server;
let port;

before(async () => {
  server = spawn(process.execPath, ['scripts/serve.mjs', 'v1', '0'], {
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let errors = '';
  server.stderr.on('data', chunk => { errors += chunk; });
  const started = once(server.stdout, 'data').then(([chunk]) => {
    const match = String(chunk).match(/127\.0\.0\.1:(\d+)/);
    assert.ok(match, '服务应输出监听地址');
    port = Number(match[1]);
  });
  const exited = once(server, 'exit').then(([code]) => {
    throw new Error(`服务启动失败 (${code}): ${errors}`);
  });
  await Promise.race([started, exited]);
});

after(async () => {
  if (server && server.exitCode === null) {
    server.kill();
    await once(server, 'exit');
  }
});

function request(path, requestPort = port) {
  return new Promise((resolve, reject) => {
    http.get({ host: '127.0.0.1', port: requestPort, path }, response => {
      let body = '';
      response.setEncoding('utf8');
      response.on('data', chunk => { body += chunk; });
      response.on('end', () => resolve({ status: response.statusCode, body }));
    }).on('error', reject);
  });
}

test('合法版本返回登录页面', async () => {
  const response = await request('/');
  assert.equal(response.status, 200);
  assert.match(response.body, /Log in/);
});

for (const version of ['v2', ...MUTANTS.map((mutant) => mutant.id)]) {
  test(`合法版本 ${version} 返回页面`, async () => {
    const child = spawn(process.execPath, ['scripts/serve.mjs', version, '0']);
    try {
      const [chunk] = await once(child.stdout, 'data');
      const address = String(chunk).match(/127\.0\.0\.1:(\d+)/);
      assert.ok(address, '服务应输出监听地址');
      const response = await request('/', Number(address[1]));
      assert.equal(response.status, 200);
      assert.match(response.body, /Vibe Testing Demo/);
    } finally {
      child.kill('SIGTERM');
      await once(child, 'exit');
    }
  });
}

test('mutant-03 返回第五次锁定的页面', async () => {
  const child = spawn(process.execPath, ['scripts/serve.mjs', 'mutant-03', '0']);
  try {
    const [chunk] = await once(child.stdout, 'data');
    const address = String(chunk).match(/127\.0\.0\.1:(\d+)/);
    assert.ok(address, '服务应输出监听地址');
    const response = await request('/', Number(address[1]));
    assert.equal(response.status, 200);
    assert.match(response.body, /failedAttempts >= 5/);
    assert.doesNotMatch(response.body, /failedAttempts >= 3/);
  } finally {
    child.kill('SIGTERM');
    await once(child, 'exit');
  }
});

test('不存在的资源返回 404', async () => {
  const response = await request('/missing.html');
  assert.equal(response.status, 404);
});

test('路径穿越请求被拒绝', async () => {
  const response = await request('/%2e%2e/package.json');
  assert.equal(response.status, 400);
});

test('未知版本启动失败', async () => {
  const child = spawn(process.execPath, ['scripts/serve.mjs', 'unknown', '0']);
  let errors = '';
  child.stderr.on('data', chunk => { errors += chunk; });
  const [code] = await once(child, 'exit');
  assert.notEqual(code, 0);
  assert.match(errors, /Unsupported APP_VERSION/);
});

test('SIGTERM 时服务正常关闭', async () => {
  const child = spawn(process.execPath, ['scripts/serve.mjs', 'v1', '0']);
  await once(child.stdout, 'data');
  child.kill('SIGTERM');
  const [code, signal] = await once(child, 'exit');
  assert.equal(code, 0);
  assert.equal(signal, null);
});
