// 7 组精确变异：每组只注入一个缺陷，用于证明对应生成用例的断言有效。
// 锚点必须能在 app/v1/index.html 中唯一命中；v1 改动后这里会显式报错，避免变异悄悄失效。

export const MUTANTS = [
  {
    id: 'mutant-01',
    intent: 'VT-INT-01',
    name: '登录成功文案',
    search: "loginStatus.textContent = 'Welcome, demo';",
    replacement: "loginStatus.textContent = 'Welcome, user';",
    failureText: 'Welcome, demo',
  },
  {
    id: 'mutant-02',
    intent: 'VT-INT-02',
    name: '错误密码提示',
    search: "'Invalid credentials'",
    replacement: "'Login failed'",
    failureText: 'Invalid credentials',
  },
  {
    id: 'mutant-03',
    intent: 'VT-INT-03',
    name: '账号锁定阈值',
    search: 'failedAttempts >= 3',
    replacement: 'failedAttempts >= 5',
    all: true,
    failureText: 'Account locked',
  },
  {
    id: 'mutant-04',
    intent: 'VT-INT-04',
    name: '待办复选框名称大小写',
    search: "checkbox.setAttribute('aria-label', text);",
    replacement: "checkbox.setAttribute('aria-label', text.toUpperCase());",
    failureText: 'Write tests',
  },
  {
    id: 'mutant-05',
    intent: 'VT-INT-05',
    name: '待办复选框无法保持勾选',
    search: "checkbox.setAttribute('aria-label', text);",
    replacement:
      "checkbox.setAttribute('aria-label', text);\n      checkbox.addEventListener('change', () => { checkbox.checked = false; });",
    failureText: 'did not change its state',
  },
  {
    id: 'mutant-06',
    intent: 'VT-INT-06',
    name: '删除按钮无响应',
    search: "remove.addEventListener('click', () => item.remove());",
    replacement: "remove.addEventListener('click', () => {});",
    failureText: 'toHaveCount',
  },
  {
    id: 'mutant-07',
    intent: 'VT-INT-07',
    name: '空白待办未校验',
    search: 'const text = input.value.trim();',
    replacement: 'const text = input.value;',
    failureText: 'Todo cannot be empty',
  },
];

export function findMutant(id) {
  return MUTANTS.find((mutant) => mutant.id === id);
}

export function applyMutant(html, id) {
  const mutant = findMutant(id);
  if (!mutant) throw new Error(`Unknown mutant: ${id}`);
  const matches = html.split(mutant.search).length - 1;
  const ok = mutant.all ? matches > 0 : matches === 1;
  if (!ok) {
    const expected = mutant.all ? 'at least once' : 'exactly once';
    throw new Error(`Mutant ${id}: anchor must match ${expected}, found ${matches}`);
  }
  return html.split(mutant.search).join(mutant.replacement);
}
