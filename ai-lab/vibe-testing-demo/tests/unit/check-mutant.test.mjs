import assert from 'node:assert/strict';
import { test } from 'node:test';
import { evaluateMutant } from '../../scripts/check-mutant.mjs';
import { MUTANTS } from '../../scripts/mutants.mjs';

const ids = ['01', '02', '03', '04', '05', '06', '07'];

function report(overrides = {}) {
  const specs = ids.map((n) => {
    const id = `VT-INT-${n}`;
    const failed = id in overrides ? overrides[id] : null;
    return {
      file: `generated/v1/${id}.spec.ts`,
      title: id,
      ok: failed === null,
      tests: [{ results: [{ status: failed === null ? 'passed' : 'failed', errors: failed ? [{ message: failed }] : [] }] }],
    };
  });
  return { suites: [{ title: 'generated', suites: [{ title: 'v1', specs }] }] };
}

test('每个变异只让目标用例失败时通过', () => {
  for (const mutant of MUTANTS) {
    const failed = mutant.failureText ?? 'boom';
    const problems = evaluateMutant(report({ [mutant.intent]: failed }), mutant);
    assert.deepEqual(problems, [], mutant.id);
  }
});

test('目标用例未失败时报错', () => {
  for (const mutant of MUTANTS) {
    assert.match(
      evaluateMutant(report(), mutant).join('\n'),
      new RegExp(`${mutant.intent}.*未失败`),
      mutant.id,
    );
  }
});

test('目标用例因其他原因失败时报错', () => {
  for (const mutant of MUTANTS.filter((item) => item.failureText)) {
    const problems = evaluateMutant(report({ [mutant.intent]: 'Timeout 5000ms' }), mutant);
    assert.match(problems.join('\n'), new RegExp(mutant.failureText), mutant.id);
  }
});

test('其他用例失败时报错', () => {
  const problems = evaluateMutant(report({ 'VT-INT-05': 'boom' }), MUTANTS[0]);
  assert.match(problems.join('\n'), /VT-INT-05.*失败/);
});

test('用例缺失时报错', () => {
  const data = report();
  data.suites[0].suites[0].specs.pop();
  assert.match(evaluateMutant(data, MUTANTS[0]).join('\n'), /VT-INT-07.*缺失/);
});

test('同一意图存在多个用例时报错', () => {
  const data = report();
  data.suites[0].suites[0].specs.push({ ...data.suites[0].suites[0].specs[0] });
  assert.match(evaluateMutant(data, MUTANTS[0]).join('\n'), /VT-INT-01.*1/);
});

test('报告无法识别时报错', () => {
  assert.match(evaluateMutant({}, MUTANTS[0]).join('\n'), /报告/);
});
