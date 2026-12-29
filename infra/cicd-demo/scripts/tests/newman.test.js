const { test } = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const { run, externalTarget } = require('../run-newman')
const { respond } = require('../newman-mock')

function output(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'newman-test-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  return dir
}

test('外部冒烟拒绝缺失、重复或本地目标', () => {
  const target = { key: 'baseUrl', value: 'https://jsonplaceholder.typicode.com' }
  assert.equal(externalTarget([target]), target.value)
  for (const values of [[], [target, target], [{ ...target, enabled: false }],
    [{ ...target, value: 'http://127.0.0.1:3001' }]]) {
    assert.throws(() => externalTarget(values), /baseUrl/)
  }
})

test('并行回归相互独立，每轮执行全部断言并生成两种报告', async t => {
  const dirs = [output(t), output(t)]
  const targets = await Promise.all(dirs.map(dir => run({ dir })))
  assert.notEqual(targets[0], targets[1])
  for (const dir of dirs) {
    assert.match(fs.readFileSync(path.join(dir, 'report.html'), 'utf8'), /<\/html>/i)
    const xml = fs.readFileSync(path.join(dir, 'junit.xml'), 'utf8')
    assert.equal(xml.match(/<testcase\b/g).length, 18)
    assert.doesNotMatch(xml, /<(failure|error)\b/)
  }
})

for (const [name, fail, pattern] of [
  ['错误状态', (req, res) => res.writeHead(500).end('[]'), /Status code is 200/],
  ['缺失字段', (req, res) => res.end('[{"id":1,"name":"A","username":"a"}]'), /First user has required properties/],
  ['慢响应', (req, res) => setTimeout(() => respond(req, res), 2100), /Response time is less than 2000ms/],
  ['连接中断', req => req.socket.destroy(), /socket hang up|ECONNRESET/i]
]) {
  test(name + '必须导致回归失败', async t => {
    const dir = output(t)
    const handler = (req, res) => {
      if (req.url !== '/users') return respond(req, res)
      res.setHeader('Content-Type', 'application/json')
      fail(req, res)
    }
    await assert.rejects(run({ dir, handler }), pattern)
    assert.match(fs.readFileSync(path.join(dir, 'junit.xml'), 'utf8'), /<(failure|error)\b/)
  })
}

test('监听失败时退出，不回退到公网；恢复后可重新运行', async t => {
  const dir = output(t)
  const listen = t.mock.method(require('node:http').Server.prototype, 'listen', function () {
    process.nextTick(() => this.emit('error', new Error('EADDRINUSE')))
  })
  await assert.rejects(run({ dir }), /EADDRINUSE/)
  listen.mock.restore()
  assert.match(await run({ dir }), /^http:\/\/127\.0\.0\.1:/)
})
