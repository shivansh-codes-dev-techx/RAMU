import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildChatRequest,
  buildSessionRequest,
  getRecoverableAuthFailure,
  waitForChatSession,
} from './sessionAuth.js'

test('authenticated chat sends cookies without moving account auth to a header', () => {
  const request = buildChatRequest({ apiBase: 'http://localhost:8000', message: 'नमस्ते', sessionId: 'account-session', sessionToken: '' })
  assert.equal(request.options.credentials, 'include')
  assert.equal(request.options.headers['X-Session-Token'], undefined)
})

test('anonymous chat sends the session token and cookies', () => {
  const request = buildChatRequest({ apiBase: 'http://localhost:8000', message: 'गेहूँ', sessionId: 'anonymous-session', sessionToken: 'in-memory-token' })
  assert.equal(request.options.credentials, 'include')
  assert.equal(request.options.headers['X-Session-Token'], 'in-memory-token')
})

test('session creation uses credentials include', () => {
  const request = buildSessionRequest('http://localhost:8000')
  assert.equal(request.options.credentials, 'include')
})

test('chat waits for a pending session initialization', async () => {
  let createCalled = false
  let resolvePending
  const pending = new Promise(resolve => { resolvePending = resolve })
  const resultPromise = waitForChatSession({
    currentSession: { sessionId: '' },
    pendingSession: pending,
    createSession: () => { createCalled = true; return Promise.resolve({ sessionId: 'new' }) },
  })
  resolvePending({ sessionId: 'ready' })
  assert.deepEqual(await resultPromise, { sessionId: 'ready' })
  assert.equal(createCalled, false)
})

test('missing authenticated cookie returns a recoverable login state', () => {
  assert.deepEqual(getRecoverableAuthFailure(401, true), {
    authState: 'unauthenticated',
    message: 'लॉगिन सत्र समाप्त हो गया है। कृपया फिर से लॉगिन करें।',
  })
})
