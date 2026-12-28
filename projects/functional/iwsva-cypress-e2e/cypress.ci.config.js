const { defineConfig } = require('cypress')

module.exports = defineConfig({
  e2e: {
    baseUrl: null,
    setupNodeEvents(on, config) {
      // 环境变量也不能让离线 smoke 依赖外部服务。
      config.baseUrl = null
      return config
    },
  },
})
