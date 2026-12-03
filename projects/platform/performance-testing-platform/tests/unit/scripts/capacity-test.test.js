/**
 * capacity-test.sh 行为级回归测试 (DEF-029)
 *
 * 断言：串行执行、服务器未启动时非 0 退出且不运行 k6、k6 失败时返回其退出码
 */

const { spawnSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const SCRIPT = path.join(__dirname, '../../../scripts/capacity-test.sh');

function run({ curlExit = 0, k6Exit = 0, preflight = 'true', restart = 'true' }) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'capacity-test-'));
  const markerK6 = path.join(tmp, 'k6-called');
  fs.writeFileSync(path.join(tmp, 'curl'), `#!/bin/bash\nexit ${curlExit}\n`, { mode: 0o755 });
  fs.writeFileSync(
    path.join(tmp, 'k6'),
    `#!/bin/bash\necho called >> "${markerK6}"\nexit ${k6Exit}\n`,
    { mode: 0o755 }
  );
  const result = spawnSync('bash', [SCRIPT], {
    encoding: 'utf8',
    env: {
      ...process.env,
      PATH: `${tmp}:${process.env.PATH}`,
      CAPACITY_PREFLIGHT_CMD: preflight,
      CAPACITY_RESTART_CMD: restart,
      CAPACITY_COLLECT_CMD: 'sleep 30',
      CAPACITY_HEALTH_RETRIES: '1',
    },
  });
  const k6Called = fs.existsSync(markerK6);
  fs.rmSync(tmp, { recursive: true, force: true });
  return { ...result, k6Called };
}

describe('capacity-test.sh (DEF-029)', () => {
  afterAll(() => {
    fs.rmSync(path.join(__dirname, '../../../reports/k6-capacity.html'), { force: true });
  });

  test('preflight 失败 → 非 0 退出且不运行 k6', () => {
    const r = run({ preflight: 'false' });
    expect(r.status).not.toBe(0);
    expect(r.k6Called).toBe(false);
  });

  test('restart 失败 → 非 0 退出且不运行 k6', () => {
    const r = run({ restart: 'false' });
    expect(r.status).not.toBe(0);
    expect(r.k6Called).toBe(false);
  });

  test('服务器健康检查失败 → 非 0 退出且不运行 k6', () => {
    const r = run({ curlExit: 7 });
    expect(r.status).not.toBe(0);
    expect(r.k6Called).toBe(false);
  });

  test('k6 阈值失败 → 返回 k6 退出码 (99)', () => {
    const r = run({ k6Exit: 99 });
    expect(r.k6Called).toBe(true);
    expect(r.status).toBe(99);
  });

  test('k6 成功 → 退出 0', () => {
    const r = run({});
    expect(r.k6Called).toBe(true);
    expect(r.status).toBe(0);
  });
});
