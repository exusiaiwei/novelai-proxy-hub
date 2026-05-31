<script setup lang="ts">
import { ref } from 'vue'
import { NCard, NForm, NFormItem, NInput, NButton, NSpace, useMessage } from 'naive-ui'
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()
const message = useMessage()

const username = ref('')
const password = ref('')
const loading = ref(false)

async function handleLogin() {
  if (!username.value || !password.value) return
  loading.value = true
  try {
    await auth.login(username.value, password.value)
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || 'Login failed')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card-wrapper">
      <div class="auth-brand">
        <div class="brand-mark"></div>
        <h1 class="brand-title">NAI Site</h1>
        <p class="brand-sub">Community Image Generation</p>
      </div>
      <NCard class="auth-card" :bordered="false">
        <NForm @submit.prevent="handleLogin">
          <NFormItem label="Username">
            <NInput v-model:value="username" placeholder="Enter username" />
          </NFormItem>
          <NFormItem label="Password">
            <NInput v-model:value="password" type="password" placeholder="Enter password" @keyup.enter="handleLogin" />
          </NFormItem>
          <NSpace vertical :size="12">
            <NButton type="primary" block :loading="loading" @click="handleLogin">
              Login
            </NButton>
            <NButton quaternary block class="switch-btn" @click="router.push('/register')">
              Register with Invite Code
            </NButton>
          </NSpace>
        </NForm>
      </NCard>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 85vh;
}

.auth-card-wrapper {
  width: 100%;
  max-width: 380px;
}

.auth-brand {
  text-align: center;
  margin-bottom: 24px;
}

.brand-mark {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: linear-gradient(135deg, #b89838, #e0c850);
  margin: 0 auto 12px;
}

.brand-title {
  font-size: 24px;
  font-weight: 700;
  background: linear-gradient(90deg, #dfca4f, #b89838);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.brand-sub {
  font-size: 13px;
  color: #5a6e5a;
  margin-top: 4px;
}

.auth-card {
  background: #112a32 !important;
  border: 1px solid #2a6e6e33 !important;
  border-radius: 12px !important;
}

.switch-btn {
  color: #8a8570 !important;
  font-size: 13px;
}
</style>
