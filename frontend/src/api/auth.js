const TOKEN_KEY = 'pethope_token'

export function salvarToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function obterToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function removerToken() {
  localStorage.removeItem(TOKEN_KEY)
}
