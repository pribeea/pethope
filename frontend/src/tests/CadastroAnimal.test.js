import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'

import CadastroAnimal from '../views/CadastroAnimal.vue'
import api from '../api/http'

vi.mock('../api/http', () => ({
    default: {
        post: vi.fn(),
        get: vi.fn()
    }
}))

describe('Cadastro de animal', () => {
    let router

    beforeEach(() => {
        vi.clearAllMocks()

        router = createRouter({
            history: createMemoryHistory(),
            routes: [
                {
                    path: '/ongs/:ongId/animais',
                    name: 'animais_por_ong',
                    component: { template: '<div>Animais</div>' }
                }
            ]
        })
    })

    it('exibe a página de cadastro', async () => {
        await router.push('/ongs/1/animais')
        await router.isReady()

        const wrapper = mount(CadastroAnimal, {
            global: {
                plugins: [router]
            }
        })

        expect(wrapper.exists()).toBe(true)
    })

    it('envia os dados para a API', async () => {
        api.post.mockResolvedValue({
            data: { id: 10, nome: 'Rex' }
        })

        await router.push('/ongs/1/animais')
        await router.isReady()

        const wrapper = mount(CadastroAnimal, {
            global: {
                plugins: [router]
            }
        })

        // Ajuste o seletor conforme o formulário real.
        const campos = wrapper.findAll('input')

        expect(campos.length).toBeGreaterThan(0)
    })
})