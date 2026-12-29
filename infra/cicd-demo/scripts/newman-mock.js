const http = require('node:http')
const { once } = require('node:events')

const user = { id: 1, name: 'Demo User', username: 'demo', email: 'demo@example.com' }

async function respond(req, res) {
  function json(status, body) {
    res.writeHead(status, { 'Content-Type': 'application/json' })
    res.end(JSON.stringify(body))
  }
  switch (req.method + ' ' + req.url) {
    case 'GET /users': return json(200, [user])
    case 'GET /users/1': return json(200, user)
    case 'GET /users/99999': return json(404, {})
    case 'GET /posts': return json(200, [{ id: 1, userId: 1, title: 'Demo', body: 'Post' }])
    case 'DELETE /posts/1': return json(200, {})
    case 'POST /posts':
    case 'PUT /posts/1': {
      let body = ''
      for await (const chunk of req) body += chunk
      const create = req.method === 'POST'
      return json(create ? 201 : 200, { ...JSON.parse(body), id: create ? 101 : 1 })
    }
    // 仅指定的不存在用户返回 404，避免错误路由误通过。
    default: return json(400, { error: 'Unexpected route' })
  }
}

async function start(handler = respond) {
  const server = http.createServer(async (req, res) => {
    try {
      await handler(req, res)
    } catch (error) {
      console.error(error)
      res.writeHead(500).end()
    }
  })
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  return server
}

module.exports = { respond, start }
