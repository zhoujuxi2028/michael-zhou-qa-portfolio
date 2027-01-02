import BasePage from '../support/pages/BasePage'
import ConfigManager from '../support/config/ConfigManager'

describe('Cypress 缺失凭据', () => {
  it('拒绝未配置凭据的登录', () => {
    cy.on('fail', (error) => {
      expect(error.message).to.include('Username and password must be provided')
    })
    new BasePage().login()
  })

  it('配置校验报告缺失凭据', () => {
    cy.on('fail', (error) => {
      expect(error.message).to.include('Missing required configuration: username, password')
    })
    ConfigManager.validate()
  })
})
