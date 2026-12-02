<script setup lang="ts">
import { ref } from 'vue'
import { NCard, NForm, NFormItem, NInput, NButton, NSpace, NCheckbox, useMessage } from 'naive-ui'
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()
const message = useMessage()

const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const inviteCode = ref('')
const agreeTos = ref(false)
const loading = ref(false)

async function handleRegister() {
  if (!username.value || !password.value || !inviteCode.value) return
  if (password.value !== confirmPassword.value) {
    message.error('Passwords do not match')
    return
  }
  if (!agreeTos.value) {
    message.error('You must agree to the Terms of Service and Privacy Policy')
    return
  }
  loading.value = true
  try {
    await auth.register(username.value, password.value, inviteCode.value)
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || 'Registration failed')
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
        <p class="brand-sub">Join with an Invite Code</p>
      </div>
      <NCard class="auth-card" :bordered="false">
        <NForm @submit.prevent="handleRegister">
          <NFormItem label="Invite Code">
            <NInput v-model:value="inviteCode" placeholder="Paste your invite code" />
          </NFormItem>
          <NFormItem label="Username">
            <NInput v-model:value="username" placeholder="3-30 chars, letters/numbers/underscore" />
          </NFormItem>
          <NFormItem label="Password">
            <NInput v-model:value="password" type="password" placeholder="At least 6 characters" />
          </NFormItem>
          <NFormItem label="Confirm Password">
            <NInput v-model:value="confirmPassword" type="password" placeholder="Confirm password" @keyup.enter="handleRegister" />
          </NFormItem>
          <NFormItem>
            <NCheckbox v-model:checked="agreeTos">
              I have read and agree to the
              <a href="/terms" target="_blank" class="legal-link">Terms of Service</a>
              and
              <a href="/privacy" target="_blank" class="legal-link">Privacy Policy</a>
            </NCheckbox>
          </NFormItem>
          <NSpace vertical :size="12">
            <NButton type="primary" block :loading="loading" :disabled="!agreeTos" @click="handleRegister">
              Register
            </NButton>
            <NButton quaternary block class="switch-btn" @click="router.push('/login')">
              Already have an account? Login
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

.legal-link {
  color: #b89838;
  text-decoration: none;
}
.legal-link:hover {
  color: #dfca4f;
  text-decoration: underline;
}
</style>
