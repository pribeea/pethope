<template>
  <header class="navbar-global">
    <router-link class="navbar-logo" :to="dashboardPath">
      <img src="/pata-branca.png" class="navbar-logo-pata" alt="" />
      <span>PetHope</span>
    </router-link>

    <nav v-if="carregado" class="navbar-menu">
      <router-link :to="dashboardPath">Início</router-link>

      <!-- ONG -->
      <template v-if="sessao === 'ong'">
        <router-link v-if="ongId"
          :to="{ name: 'animais', params: { ongId: ongId } }">Meus animais</router-link>

        <router-link
          :to="{ name: 'solicitacoes', params: { ongId: ongId } }">Adoções</router-link>

        <router-link
          :to="{name: 'atividades_ong', params: { ongId: ongId }}">Voluntários</router-link>

        <router-link
          :to="{ name: 'doacoes_recebidas', params: { ongId: ongId } }">Doações</router-link>

        <router-link to="/perfil">Perfil</router-link>
      </template>

      <!-- Voluntário -->
      <template v-else-if="sessao === 'voluntario'">
        <router-link to="/atividades">Atividades</router-link>
        <router-link to="/minhas-atividades-voluntario">Minhas atividades</router-link>
        <router-link to="/ongs">Adotar</router-link>
        <router-link to="/minhas_adocoes">Minhas adoções</router-link>
        <router-link to="/doacoes">Doações</router-link>
        <router-link to="/perfil">Perfil</router-link>
      </template>

      <!-- Adotante -->
      <template v-else>
        <router-link to="/ongs">Adotar</router-link>
        <router-link to="/minhas_adocoes">Minhas adoções</router-link>
        <router-link to="/doacoes">Doações</router-link>
        <router-link to="/perfil">Perfil</router-link>
      </template>
    </nav>
  </header>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'

const router = useRouter()

// 'ong' | 'voluntario' | 'usuario' (adotante)
const sessao = ref('usuario')
const ongId = ref(null)
const carregado = ref(false)

const dashboardPath = computed(() => {
  if (sessao.value === 'ong') {
    return '/dashboard_ong'
  }

  if (sessao.value === 'voluntario') {
    return '/dashboard_voluntario'
  }

  return '/dashboard_adotante'
})

async function carregarSessao() {
  try {
    const { data } = await http.get('/api/auth/me')

    if (data.autenticado && data.tipo_sessao === 'ong') {
      sessao.value = 'ong'
      ongId.value = data.id
    } else if (data.autenticado && data.tipo_usuario === 'voluntario') {
      sessao.value = 'voluntario'
      ongId.value = null
    } else {
      sessao.value = 'usuario'
      ongId.value = null
    }
  } catch (erro) {
    sessao.value = 'usuario'
    ongId.value = null

    console.error('Erro ao carregar sessão:', erro)
  } finally {
    carregado.value = true
  }
}

async function sair() {
  try {
    await http.post('/api/auth/logout')
  } finally {
    router.push('/')
  }
}

onMounted(carregarSessao)
</script>

<style src="../styles/navbar.css"></style>
