const fs = require('node:fs')
const path = require('node:path')
const newman = require('newman')
const { start } = require('./newman-mock')
const collection = require('../postman/api-collection.json')
const environment = require('../postman/environment.json')

function externalTarget(values) {
  const targets = values.filter(v => v.key === 'baseUrl')
  if (targets.length !== 1 || targets[0].enabled === false ||
      targets[0].value !== 'https://jsonplaceholder.typicode.com') {
    throw new Error('外部冒烟 baseUrl 配置错误')
  }
  return targets[0].value
}

async function run({ external = false, dir, handler, cli = false }) {
  const requests = collection.item.flatMap(group => group.item)
  if (requests.length !== 7 || requests.some(({ request: { url } }) =>
    url.host.join('.') !== '{{baseUrl}}' || !url.raw.startsWith('{{baseUrl}}/') ||
    url.protocol || url.port)) throw new Error('集合请求数量或目标不符')

  fs.mkdirSync(dir, { recursive: true })
  const html = path.join(dir, 'report.html')
  const xml = path.join(dir, 'junit.xml')
  for (const file of [html, xml]) fs.rmSync(file, { force: true })

  const server = external ? null : await start(handler)
  try {
    const baseUrl = external ? externalTarget(environment.values) :
      'http://127.0.0.1:' + server.address().port
    const values = environment.values.filter(v => v.key !== 'baseUrl')
    values.push({ key: 'baseUrl', value: baseUrl, enabled: true })
    console.log('Newman target:', baseUrl)
    const summary = await new Promise((resolve, reject) => {
      newman.run({
        collection: structuredClone(collection),
        environment: { ...environment, values },
        timeoutRequest: 10000,
        ignoreRedirects: true,
        reporters: cli ? ['cli', 'htmlextra', 'junit'] : ['htmlextra', 'junit'],
        reporter: { htmlextra: { export: html }, junit: { export: xml } }
      }, (error, result) => error ? reject(error) : resolve(result))
    })
    const { failures, stats, executions } = summary.run
    if (failures.length) {
      throw new Error(failures.map(({ error }) => [error.test, error.message].join(' ')).join('\n'))
    }
    if (stats.requests.total !== 7 || stats.assertions.total !== 18 ||
        stats.assertions.pending || stats.assertions.failed ||
        executions.some(e => new URL(e.request.url.toString()).origin !== baseUrl ||
          e.assertions?.some(a => a.skipped))) {
      throw new Error('请求目标、请求数或断言结果异常')
    }
    if (![html, xml].every(file => fs.statSync(file).size > 0)) throw new Error('报告为空')
    return baseUrl
  } finally {
    if (server) await new Promise(resolve => server.close(resolve))
  }
}

if (require.main === module) {
  const mode = process.argv[2]
  if (!['local', 'external'].includes(mode)) throw new Error('请指定 local 或 external')
  const external = mode === 'external'
  const dir = external ? 'newman/external' : 'newman'
  run({ external, dir, cli: true }).catch(error => {
    console.error(error)
    process.exitCode = 1
  })
}

module.exports = { run, externalTarget }
