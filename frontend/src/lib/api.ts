const API_URL = (
  import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
).replace(/\/+$/, '')

type ApiOptions = RequestInit & {
  token?: string
}

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiRequest<T>(
  path: string,
  options: ApiOptions = {},
): Promise<T> {
  const { token, headers: customHeaders, ...requestOptions } = options
  const headers = new Headers(customHeaders)

  if (requestOptions.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}${path}`, {
      ...requestOptions,
      headers,
    })
  } catch {
    throw new ApiError(
      'Não foi possível ligar à API. Verifica se o backend está em execução.',
      0,
    )
  }

  if (!response.ok) {
    let message = 'Ocorreu um erro ao comunicar com o servidor.'

    try {
      const data = await response.json()
      if (typeof data.detail === 'string') {
        message = data.detail
      } else if (Array.isArray(data.detail)) {
        message = data.detail
          .map((item: { msg?: string }) => item.msg || 'Dados inválidos')
          .join('; ')
      }
    } catch {
      // Mantém a mensagem padrão quando a resposta não contém JSON.
    }

    throw new ApiError(message, response.status)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json() as Promise<T>
}
