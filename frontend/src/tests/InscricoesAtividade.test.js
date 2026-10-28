import { mount, flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import InscricoesAtividade from '../views/InscricoesAtividade.vue'

const { getMock, putMock, pushMock, routeMock, state } = vi.hoisted(() => ({
  getMock: vi.fn(),
  putMock: vi.fn(),
  pushMock: vi.fn(),
  routeMock: {
    params: { atividadeId: '1' }
  },
  state: {
    sessao: {
      autenticado: true,
      tipo_sessao: 'ong'
    },
    inscricoes: []
  }
}))

vi.mock('../api/http', () => ({
  default: {
    get: getMock,
    put: putMock
  }
}))

vi.mock('vue-router', () => ({
  useRoute: () => routeMock,
  useRouter: () => ({
    push: pushMock
  })
}))

describe('Página de inscrições de atividades', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    state.sessao = {
      autenticado: true,
      tipo_sessao: 'ong'
    }

    state.inscricoes = [
      {
        id: 1,
        voluntario_nome: 'Maria Silva',
        voluntario_email: 'maria@email.com',
        telefone: '84999999999',
        motivo: 'Quero ajudar os animais',
        status: 'Pendente'
      }
    ]

    getMock.mockImplementation((url) => {
      if (url === '/api/auth/me') {
        return Promise.resolve({ data: state.sessao })
      }

      return Promise.resolve({ data: state.inscricoes })
    })

    putMock.mockResolvedValue({ data: {} })
  })

  it('deve exibir os voluntários inscritos', async () => {
    const wrapper = mount(InscricoesAtividade)

    await flushPromises()

    expect(wrapper.text()).toContain('Maria Silva')
    expect(wrapper.text()).toContain('maria@email.com')
    expect(wrapper.text()).toContain('Quero ajudar os animais')
    expect(wrapper.text()).toContain('Pendente')
  })

  it('deve mostrar uma mensagem quando não houver inscrições', async () => {
    state.inscricoes = []

    const wrapper = mount(InscricoesAtividade)

    await flushPromises()

    expect(wrapper.text()).toContain(
      'Ainda não há voluntários inscritos.'
    )
  })

  it('deve enviar o status Aprovada ao clicar em Aprovar', async () => {
    const wrapper = mount(InscricoesAtividade)

    await flushPromises()

    await wrapper.get('.btn-aprovar').trigger('click')
    await flushPromises()

    expect(putMock).toHaveBeenCalledWith(
      '/api/inscricoes-atividade/1/status',
      null,
      {
        params: {
          status_novo: 'Aprovada'
        }
      }
    )
  })

  it('deve enviar o status Recusada ao clicar em Recusar', async () => {
    const wrapper = mount(InscricoesAtividade)

    await flushPromises()

    await wrapper.get('.btn-recusar').trigger('click')
    await flushPromises()

    expect(putMock).toHaveBeenCalledWith(
      '/api/inscricoes-atividade/1/status',
      null,
      {
        params: {
          status_novo: 'Recusada'
        }
      }
    )
  })

  it('deve redirecionar para o login se a sessão não for de uma ONG', async () => {
    state.sessao = {
      autenticado: true,
      tipo_sessao: 'voluntario'
    }

    mount(InscricoesAtividade)

    await flushPromises()

    expect(pushMock).toHaveBeenCalledWith('/login_ong')
  })
})
