export const buildSessionRequest = (apiBase) => ({
  url: `${apiBase}/api/v1/sessions`,
  options: { method: 'POST', credentials: 'include' },
})

export const buildChatRequest = ({ apiBase, message, sessionId, sessionToken, signal }) => ({
  url: `${apiBase}/api/v1/chat`,
  options: {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(sessionToken ? { 'X-Session-Token': sessionToken } : {}),
    },
    body: JSON.stringify({ message, session_id: sessionId }),
    signal,
  },
})

export const waitForChatSession = ({ currentSession, pendingSession, createSession }) => {
  if (pendingSession) return pendingSession
  if (currentSession?.sessionId) return Promise.resolve(currentSession)
  return createSession()
}

export const getRecoverableAuthFailure = (status, authenticated) => {
  if (status !== 401 && status !== 403) return null
  return {
    authState: authenticated ? 'unauthenticated' : null,
    message: authenticated
      ? 'लॉगिन सत्र समाप्त हो गया है। कृपया फिर से लॉगिन करें।'
      : 'चैट सत्र समाप्त हो गया है। कृपया फिर से प्रयास करें।',
  }
}
