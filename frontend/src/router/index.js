import { createRouter, createWebHistory } from 'vue-router'

import Home from '../views/Home.vue'
import Cadastro from '../views/Cadastro.vue'
import OpcoesLogin from '../views/OpcoesLogin.vue'
import Login from '../views/Login.vue'
import CadastroOng from '../views/CadastroOng.vue'
import LoginOng from '../views/LoginOng.vue'
import ListaOngs from '../views/Listaongs.vue'
import AnimaisPorOng from '../views/Animaisporong.vue'
import CadastroAnimal from '../views/CadastroAnimal.vue'
import ListaAnimais from '../views/ListaAnimais.vue'
import AnimalDetalhes from '../views/AnimalDetalhes.vue'
import EditarAnimal from '../views/EditarAnimal.vue'
import Adocao from '../views/Adocao.vue'
import FormularioAdocao from '../views/FormularioAdocao.vue'
import MinhasAdocoes from '../views/MinhasAdocoes.vue'
import Solicitacoes from '../views/Solicitacoes.vue'
import DashboardAdotante from '../views/DashboardAdotante.vue'
import DashboardVoluntario from '../views/DashboardVoluntario.vue'
import DashboardOng from '../views/DashboardOng.vue'
import MuralAtividades from '../views/MuralAtividades.vue'
import CadastroAtividade from '../views/CadastroAtividade.vue'
import FormularioVoluntario from '../views/FormularioVoluntario.vue'
import InscricoesAtividade from '../views/InscricoesAtividade.vue'
import MinhasAtividadesOng from '../views/MinhasAtividadesOng.vue'
import MinhasAtividadesVoluntario from '../views/MinhasAtividadesVoluntario.vue'
import AtividadeDetalhe from '../views/AtividadeDetalhe.vue'
import Doacoes from '../views/Doacoes.vue'
import FormularioDoacao from '../views/FormularioDoacao.vue'
import PagamentoDoacao from '../views/PagamentoDoacao.vue'
import MinhasDoacoes from '../views/MinhasDoacoes.vue'
import DoacoesRecebidas from '../views/DoacoesRecebidas.vue'
import Perfil from '../views/Perfil.vue'

const routes = [
  { path: '/', name: 'home', component: Home },
  { path: '/cadastro', name: 'cadastro', component: Cadastro },
  { path: '/opcoes_login', name: 'opcoes_login', component: OpcoesLogin },
  { path: '/login', name: 'login', component: Login },
  { path: '/cadastro_ong', name: 'cadastro_ong', component: CadastroOng },
  { path: '/login_ong', name: 'login_ong', component: LoginOng },
  { path: '/ongs', name: 'ongs', component: ListaOngs },
  { path: '/ongs/:ongId/animais', name: 'animais_por_ong', component: AnimaisPorOng, props: true },
  { path: '/ongs/:ongId/animais/cadastrar', name: 'cadastro_animal', component: CadastroAnimal },
  { path: '/ongs/:ongId/animais', name: 'animais', component: ListaAnimais },
  { path: '/ongs/:ongId/animais/:id', name: 'animal_detalhes', component: AnimalDetalhes, props: true },
  { path: '/ongs/:ongId/animais/:id/editar', name: 'editar_animal', component: EditarAnimal, props: true },
  { path: '/adocao', name: 'adocao', component: Adocao },
  { path: '/ongs/:ongId/animais/:id/adotar', name: 'formulario_adocao', component: FormularioAdocao, props: true },
  { path: '/minhas_adocoes', name: 'minhas_adocoes', component: MinhasAdocoes },
  { path: '/ong/:ongId/animais/adocoes', name: 'solicitacoes', component: Solicitacoes },
  { path: '/dashboard_adotante', name: 'dashboard_adotante', component: DashboardAdotante },
  { path: '/dashboard_voluntario', name: 'dashboard_voluntario', component: DashboardVoluntario },
  { path: '/dashboard_ong', name: 'dashboard_ong', component: DashboardOng },
  { path: '/atividades', name: 'atividades', component: MuralAtividades },
  { path: '/ongs/:ongId/atividades/cadastrar', name: 'cadastrar_atividade', component: CadastroAtividade },
  { path: '/formulario-voluntario/:atividadeId', name: 'formulario_voluntario', component: FormularioVoluntario, props: true },
  { path: '/ongs/:ongId/atividades/:atividadeId/inscricoes', name: 'inscricoes_atividade', component: InscricoesAtividade, props: true },
  { path: '/ongs/:ongId/atividades', name: 'atividades_ong', component: MinhasAtividadesOng },
  { path: '/minhas-atividades-voluntario', name: 'minhas_atividades_voluntario', component: MinhasAtividadesVoluntario },
  { path: '/atividades/:atividadeId', name: 'detalhes_atividade', component: AtividadeDetalhe, props: true },
  { path: '/doacoes', name: 'doacoes', component: Doacoes },
  { path: '/doar/:ongId', name: 'formulario_doacao', component: FormularioDoacao, props: true },
  { path: '/doacao/:id/pagamento', name: 'pagamento_doacao', component: PagamentoDoacao, props: true },
  { path: '/minhas-doacoes', name: 'minhas_doacoes', component: MinhasDoacoes },
  { path: '/ongs/:ongId/doacoes', name: 'doacoes_recebidas', component: DoacoesRecebidas },
  { path: '/perfil', name: 'perfil', component: Perfil},
]


const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
