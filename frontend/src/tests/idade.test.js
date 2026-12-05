import { describe, it, expect } from 'vitest'
import { formatarIdade } from '../utils/idade'

describe('formatarIdade', () => {
  it('usa o singular quando a idade é 1', () => {
    expect(formatarIdade(1, 'anos')).toBe('1 ano')
    expect(formatarIdade(1, 'meses')).toBe('1 mês')
  })

  it('usa o plural nos demais casos', () => {
    expect(formatarIdade(2, 'anos')).toBe('2 anos')
    expect(formatarIdade(6, 'meses')).toBe('6 meses')
  })

  it('aceita a unidade em maiúsculas ou já no singular', () => {
    expect(formatarIdade(1, 'Anos')).toBe('1 ano')
    expect(formatarIdade(3, 'ano')).toBe('3 anos')
  })

  it('mostra só o número quando não há unidade', () => {
    expect(formatarIdade(4)).toBe('4')
  })

  it('informa quando a idade não foi preenchida', () => {
    expect(formatarIdade(null, 'anos')).toBe('Não informada')
    expect(formatarIdade(undefined)).toBe('Não informada')
  })
})
