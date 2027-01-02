const { defineConfig } = require('cypress')
const exposePublicConfig = require('./cypress/public-config')

module.exports = defineConfig({
  e2e: {
    baseUrl: null,
    specPattern: ['cypress/e2e/**/*.cy.js', 'cypress/compatibility/**/*.cy.js'],
    setupNodeEvents(on, config) {
      exposePublicConfig(config)
      if (config.env.compatibilityMissingCredentials) {
        delete config.env.username
        delete config.env.password
      }
      if (config.env.compatibilityMockTasks) {
        on('task', {
          verifyDirectories: () => ({ allExist: true }),
          checkAllServices: () => ({ allRunning: true })
        })
      }
      // 环境变量也不能让离线 smoke 依赖外部服务。
      config.baseUrl = null
      return config
    },
  },
})
