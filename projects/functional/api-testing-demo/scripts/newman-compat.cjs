// 在两个独立项目的 npm 安装阶段适配旧版 Newman 的 CommonJS 接口。
// 上游支持 Faker 10、csv-parse 7 后连同对应 overrides 一起移除。
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')

function replaceImport(file, oldImport, newImport) {
  const source = fs.readFileSync(file, 'utf8')
  if (source.includes(newImport)) return
  assert.equal(source.split(oldImport).length, 2, '上游实现已变化，请复核兼容逻辑：' + file)
  fs.writeFileSync(file, source.replace(oldImport, newImport))
}

const modules = path.resolve(__dirname, '../node_modules')
const newman = path.join(modules, 'newman')
if (!fs.existsSync(newman) && process.env.npm_config_omit?.includes('dev')) process.exit(0)
assert.equal(require(path.join(newman, 'package.json')).version, '6.2.3', 'Newman 已变更，请复核适配器')
assert.equal(require(path.join(modules, 'postman-collection/package.json')).version, '4.4.0', '请复核 Faker 适配器')
const dynamic = path.join(modules, 'postman-collection/lib/superstring/dynamic-variables.js')
const adapter = path.relative(path.dirname(dynamic), path.join(__dirname, 'faker-compat.cjs')).split(path.sep).join('/')
replaceImport(dynamic, "require('@faker-js/faker/locale/en')", 'require(' + JSON.stringify(adapter) + ')')
replaceImport(path.join(newman, 'lib/run/options.js'), "parseCsv = require('csv-parse'),",
  "parseCsv = require('csv-parse').parse,")

// 逐个检查导出，识别在加载时未触发的 API 变化。
for (const [name, entry] of Object.entries(require(dynamic))) {
  assert.equal(typeof entry.generator, 'function', name)
}
assert.equal(typeof require('csv-parse').parse, 'function')
