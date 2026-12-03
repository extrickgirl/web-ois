import type { User } from '~/types/api'

export default defineEventHandler(async (event) => {
  const body = await readBody<{ email: string, full_name: string, password: string }>(event)
  const registration = await callApi<User>(event, '/api/auth/register', { method: 'POST', body })
  if (registration.status !== 201) {
    setResponseStatus(event, registration.status)
    return registration.data
  }

  // Keep the entire sequence in one browser request, passing Set-Cookie from login.
  // Registration may already have succeeded if login fails; report this explicitly.
  try {
    const login = await callApi<User>(event, '/api/auth/login', {
      method: 'POST', body: { email: body.email, password: body.password },
    })
    if (login.status !== 201) {
      setResponseStatus(event, 502)
      return { detail: 'Аккаунт создан, но войти автоматически не получилось. Войдите со страницы входа.', registered: true }
    }
    setResponseStatus(event, 201)
    return login.data
  }
  catch {
    setResponseStatus(event, 502)
    return { detail: 'Аккаунт создан, но сервис входа недоступен. Войдите со страницы входа.', registered: true }
  }
})
