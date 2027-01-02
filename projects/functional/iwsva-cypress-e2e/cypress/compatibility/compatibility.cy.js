import BasePage from '../support/pages/BasePage'
import ConfigManager from '../support/config/ConfigManager'
import TestConfig from '../fixtures/test-config'
import EnvironmentSetup from '../support/setup/EnvironmentSetup'
import SetupWorkflow from '../support/workflows/SetupWorkflow'

describe('Cypress 配置兼容性', () => {
  beforeEach(() => {
    ConfigManager.reset()
  })

  it('保留公开配置覆盖且不将凭据放入同步配置', () => {
    expect(TestConfig.environment.env).to.equal('compat-test')
    expect(ConfigManager.get('env')).to.equal('compat-env')
    expect(Cypress.expose('LOG_LEVEL')).to.equal('WARN')
    expect(Cypress.expose('username')).to.equal(undefined)
    expect(Cypress.expose('password')).to.equal(undefined)
    expect(ConfigManager.getAll()).not.to.have.property('password')
    expect(ConfigManager.getAll().ssh).not.to.have.property('password')
    ConfigManager.validate().should('eq', true)
  })

  it('使用异步凭据完成登录，不依赖真实 IWSVA', () => {
    const page = new BasePage()
    cy.stub(page, 'visit')
    cy.document().then((document) => {
      document.body.innerHTML = '<form><input type="text"><input type="password"><input type="submit"></form>'
      document.querySelector('form').addEventListener('submit', (event) => event.preventDefault())
    })

    page.login()

    cy.get('input[type="text"]').then(($input) => {
      expect($input.val() === 'test-user').to.equal(true)
    })
    cy.get('input[type="password"]').then(($input) => {
      expect($input.val() === 'test-password').to.equal(true)
    })
  })

  it('异步校验凭据和模拟环境后返回前置检查结果', () => {
    Cypress.config('baseUrl', 'http://127.0.0.1:1')
    EnvironmentSetup.verifyPrerequisites().then((result) => {
      expect(result.passed).to.equal(true)
      expect(result.checks).to.deep.equal({
        baseUrl: true, credentials: true, directories: true, services: true
      })
    })
    new SetupWorkflow().verifyPrerequisites().should('eq', true)
  })
})
