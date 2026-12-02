<script setup lang="ts">
import { ref } from 'vue'
import { NButton, NCard, NForm, NFormItem, NInput, NSpace, useMessage } from 'naive-ui'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const message = useMessage()

const username = ref('')
const password = ref('')
const loading = ref(false)

async function handleLogin() {
  if (!username.value || !password.value) {
    message.warning('Please enter username and password')
    return
  }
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
    <div class="auth-glow" />
    <div class="auth-box">
      <div class="brand-head">
        <div class="emblem">✦</div>
        <h1 class="brand-name">NAI Studio</h1>
        <p class="brand-sub">Private NovelAI Darkroom & API Gateway</p>
      </div>

      <NCard :bordered="false" class="auth-card">
        <NForm label-placement="top">
          <NFormItem label="Username">
            <NInput v-model:value="username" placeholder="Enter username" @keyup.enter="handleLogin" />
          </NFormItem>
          <NFormItem label="Password">
            <NInput
              v-model:value="password"
              type="password"
              show-password-on="click"
              placeholder="Enter password"
              @keyup.enter="handleLogin"
            />
          </NFormItem>
          <NSpace vertical :size="10">
            <NButton type="primary" block size="large" :loading="loading" @click="handleLogin">
              Sign In
            </NButton>
            <NButton quaternary block class="switch-btn" @click="router.push('/register')">
              Have an invite code? Create account
            </NButton>
          </NSpace>
        </NForm>
      </NCard>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - 40px);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.auth-glow {
  position: absolute;
  width: 460px;
  height: 460px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(229, 193, 101, 0.12) 0%, rgba(167, 139, 250, 0.08) 45%, transparent 72%);
  pointer-events: none;
}

.auth-box {
  width: 100%;
  max-width: 390px;
  position: relative;
  z-index: 2;
}

.brand-head {
  text-align: center;
  margin-bottom: 22px;
}

.emblem {
  width: 44px;
  height: 44px;
  margin: 0 auto 10px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #0b0d14;
  background: linear-gradient(135deg, #e5c165 0%, #c9973b 100%);
  box-shadow: 0 6px 24px rgba(229, 193, 101, 0.3);
}

.brand-name {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-1);
}

.brand-sub {
  margin-top: 4px;
  font-size: 13px;
  color: var(--text-3);
}

.auth-card {
  border: 1px solid var(--border-subtle) !important;
  box-shadow: var(--shadow-soft);
}

.switch-btn {
  color: var(--text-3) !important;
  font-size: 12.5px;
}
</style>
