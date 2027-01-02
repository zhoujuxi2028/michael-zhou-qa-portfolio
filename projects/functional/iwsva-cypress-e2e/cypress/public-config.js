const publicKeys = [
  'ENV', 'baseUrl', 'sshHost', 'sshPort', 'LOG_LEVEL', 'PERSIST_LOGS',
  'componentVersions', 'testEnv', 'DEBUG', 'targetKernelVersion'
]

module.exports = function exposePublicConfig(config) {
  config.expose = config.expose || {}
  for (const key of publicKeys) {
    if (config.expose[key] === undefined && config.env[key] !== undefined) {
      config.expose[key] = config.env[key]
    }
  }
  return config
}
