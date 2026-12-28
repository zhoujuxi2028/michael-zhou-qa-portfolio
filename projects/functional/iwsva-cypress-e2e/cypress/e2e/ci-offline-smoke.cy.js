describe('离线 CI smoke', () => {
  it('可以在不访问 IWSVA 的情况下执行 Cypress 断言', () => {
    cy.document().then((document) => {
      document.body.innerHTML = '<main><h1>Offline Cypress smoke</h1></main>'
    })

    cy.get('main h1').should('have.text', 'Offline Cypress smoke')
  })
})
