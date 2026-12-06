import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { applyMutant, MUTANTS } from '../../scripts/mutants.mjs';

const v1 = await readFile(new URL('../../app/v1/index.html', import.meta.url), 'utf8');

test('每个变异都会改写基线页面且结果确定', () => {
  for (const mutant of MUTANTS) {
    const mutated = applyMutant(v1, mutant.id);
    assert.notEqual(mutated, v1, mutant.id);
    assert.equal(applyMutant(v1, mutant.id), mutated, mutant.id);
  }
});

test('未知变异报错', () => {
  assert.throws(() => applyMutant(v1, 'mutant-99'), /Unknown mutant/);
});

test('锚点缺失时报错', () => {
  assert.throws(() => applyMutant('<html></html>', 'mutant-01'), /anchor/);
});
