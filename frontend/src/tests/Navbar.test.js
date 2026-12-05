import { mount, flushPromises, RouterLinkStub } from '@vue/test-utils'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import Navbar from '../components/Navbar.vue'
import api from '../api/http'

vi.mock('../api/http', () => ({
  default: { get: vi.fn(), post: vi.fn() }
}))

async function montarNavbar(sessao) {
  api.get.mockResolvedValue({ data: sessao })

  const wrapper = mount(Navbar, {
    global: {
      stubs: { RouterLink: RouterLinkStub },
      mocks: { $router: { push: vi.fn() } }
    }
  })
  await flushPromises()

  const links = wrapper.findAllComponents(RouterLinkStub)
  return {
    textos: links.map(link => link.text()).filter(texto => texto !== 'PetHope'),
    inicio: links.find(link => link.text() === 'Início')?.props('to')
  }
}

describe('Navbar', () => {
  beforeEach(() => vi.clearAllMocks())

  it('mostra o menu do adotante', async () => {
    const { textos, inicio } = await montarNavbar({
      autenticado: true, tipo_sessao: 'usuario', tipo_usuario: 'adotante'
    })

    expect(textos).toEqual(
      expect.arrayContaining(['Início', 'Adotar', 'Minhas adoções', 'Doações', 'Perfil'])
    )
    expect(inicio).toBe('/dashboard_adotante')
  })

  it('mostra o menu do voluntário: atividades, adoção e doações', async () => {
    const { textos, inicio } = await montarNavbar({
      autenticado: true, tipo_sessao: 'usuario', tipo_usuario: 'voluntario'
    })

    expect(textos).toEqual([
      'Início', 'Atividades', 'Minhas atividades',
      'Adotar', 'Minhas adoções', 'Doações', 'Perfil'
    ])
    expect(inicio).toBe('/dashboard_voluntario')
  })

  it('o adotante não vê os links de atividades', async () => {
    const { textos } = await montarNavbar({
      autenticado: true, tipo_sessao: 'usuario', tipo_usuario: 'adotante'
    })

    expect(textos).not.toContain('Atividades')
    expect(textos).not.toContain('Minhas atividades')
  })

  it('mostra o menu da ONG', async () => {
    const { textos, inicio } = await montarNavbar({
      autenticado: true, tipo_sessao: 'ong', id: 1
    })

    expect(textos).toEqual(
      expect.arrayContaining(['Meus animais', 'Adoções', 'Voluntários', 'Doações', 'Perfil'])
    )
    expect(inicio).toBe('/dashboard_ong')
  })
})
