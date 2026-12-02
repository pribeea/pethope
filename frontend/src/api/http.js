import axios from 'axios'
import { obterToken, removerToken } from './auth'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
})

http.interceptors.response.use(
  response => response,
  error => {
    console.error('Erro na requisição:', error)

    if (error.response?.status === 401) {
      // Token ausente, inválido ou expirado: descarta o token salvo
      removerToken()

      if (!window.location.pathname.includes('/login')) {
        window.location.href = '/login'
      }
    }

    if (error.response?.status === 404) {
      window.location.href = '/'
    }

    return Promise.reject(error)
  }
)

http.interceptors.request.use(
  config => {
    if (import.meta.env.DEV) {
      console.log(`[API Request] ${config.method?.toUpperCase()} ${config.url}`)
    }

    // Envia o JWT em todas as requisições: Authorization: Bearer <token>
    const token = obterToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    // Logout: o header já foi montado acima; agora o token é descartado no cliente
    if (config.url?.includes('/api/auth/logout')) {
      removerToken()
    }

    return config
  },
  error => {
    return Promise.reject(error)
  }
)

export default http
