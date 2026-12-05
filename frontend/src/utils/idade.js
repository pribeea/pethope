const UNIDADES = {
  ano: { singular: 'ano', plural: 'anos' },
  anos: { singular: 'ano', plural: 'anos' },
  mes: { singular: 'mês', plural: 'meses' },
  mês: { singular: 'mês', plural: 'meses' },
  meses: { singular: 'mês', plural: 'meses' }
}

export function formatarIdade(idade, unidade) {
  if (!idade) {
    return 'Não informada'
  }

  const chave = String(unidade || '').trim().toLowerCase()
  const nomes = UNIDADES[chave]

  if (!nomes) {
    return unidade ? `${idade} ${unidade}` : `${idade}`
  }

  return `${idade} ${Number(idade) === 1 ? nomes.singular : nomes.plural}`
}
