
import { mount } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import ListaAnimais from '../views/ListaAnimais.vue'
import api from '../api/http'

vi.mock('../api/http', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn()
  }
}))

function criarRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/dashboard_ong',
        name: 'dashboard_ong',
        component: { template: '<div></div>' }
      },
      {
        path: '/ongs/:ongId/animais/:id',
        name: 'animal_detalhes',
        component: { template: '<div></div>' }
      },
      {
        path: '',
        component: { template: '<div></div>' }
      }
    ]
  })
}

describe('Lista de animais', () => {
  let router

  beforeEach(() => {
    vi.clearAllMocks()
    router = criarRouter()
  })

  it('carrega e exibe os animais', async () => {
    api.get.mockResolvedValue({
      data: [
        {
          id: 1,
          ong_id: 1,
          nome: 'Rex',
          especie: 'Cachorro',
          status: 'Disponível'
        }
      ]
    })

    const wrapper = mount(ListaAnimais, {
      global: {
        plugins: [router]
      }
    })

    await new Promise(resolve => setTimeout(resolve, 0))

    expect(wrapper.text()).toContain('Rex')
  })

  it('mostra uma mensagem quando não há animais', async () => {
    api.get.mockResolvedValue({
      data: []
    })

    const wrapper = mount(ListaAnimais, {
      global: {
        plugins: [router]
      }
    })

    await new Promise(resolve => setTimeout(resolve, 0))

    expect(wrapper.text()).toContain(
      'Nenhum pet cadastrado no momento.'
    )
  })
})
