<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { NButton, NCard, NCheckbox, NForm, NFormItem, NInput, NSpace, useMessage } from 'naive-ui'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const message = useMessage()

const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const inviteCode = ref('')
const agreeTos = ref(false)
const loading = ref(false)

onMounted(() => {
  const qCode = route.query.code
  if (typeof qCode === 'string' && qCode.trim()) {
    inviteCode.value = qCode.trim()
  }
})

async function handleRegister() {
  if (!username.value || !password.value || !inviteCode.value) {
    message.warning('Please fill in all fields')
    return
  }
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
    <div class="auth-glow" />
    <div class="auth-box">
      <div class="brand-head">
        <div class="emblem">✦</div>
        <h1 class="brand-name">Join NAI Studio</h1>
        <p class="brand-sub">Invite-only workspace · VIP codes unlock NAI V5</p>
      </div>

      <NCard :bordered="false" class="auth-card">
        <NForm label-placement="top">
          <NFormItem label="Invite Code">
            <NInput v-model:value="inviteCode" placeholder="Enter your invite code (e.g. VIP-...)" />
          </NFormItem>
          <NFormItem label="Username">
            <NInput v-model:value="username" placeholder="3–30 letters, numbers, or underscores" />
          </NFormItem>
          <NFormItem label="Password">
            <NInput v-model:value="password" type="password" show-password-on="click" placeholder="At least 6 characters" />
          </NFormItem>
          <NFormItem label="Confirm Password">
            <NInput
              v-model:value="confirmPassword"
              type="password"
              show-password-on="click"
              placeholder="Confirm password"
              @keyup.enter="handleRegister"
            />
          </NFormItem>
          <NFormItem>
            <NCheckbox v-model:checked="agreeTos">
              I have read and agree to the
              <a href="/terms" target="_blank" class="legal-link">Terms of Service</a>
              and
              <a href="/privacy" target="_blank" class="legal-link">Privacy Policy</a>
            </NCheckbox>
          </NFormItem>
          <NSpace vertical :size="10">
            <NButton
              type="primary"
              block
              size="large"
              :loading="loading"
              :disabled="!agreeTos"
              @click="handleRegister"
            >
              Create Account
            </NButton>
            <NButton quaternary block class="switch-btn" @click="router.push('/login')">
              Already have an account? Sign in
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
  background: radial-gradient(circle, rgba(167, 139, 250, 0.13) 0%, rgba(229, 193, 101, 0.08) 45%, transparent 72%);
  pointer-events: none;
}

.auth-box {
  width: 100%;
  max-width: 400px;
  position: relative;
  z-index: 2;
}

.brand-head {
  text-align: center;
  margin-bottom: 20px;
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
  background: linear-gradient(135deg, #a78bfa 0%, #e5c165 100%);
  box-shadow: 0 6px 24px rgba(167, 139, 250, 0.28);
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

.legal-link {
  color: var(--accent-gold);
  text-decoration: none;
}
.legal-link:hover {
  text-decoration: underline;
}
</style>
