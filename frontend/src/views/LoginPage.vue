<script setup lang="ts">
import { ref } from 'vue'
import { NButton, NForm, NFormItem, NInput, useMessage } from 'naive-ui'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import BrandSeal from '../components/layout/BrandSeal.vue'

const auth = useAuthStore()
const router = useRouter()
const message = useMessage()

const username = ref('')
const password = ref('')
const loading = ref(false)

async function handleLogin() {
  if (!username.value || !password.value) {
    message.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await auth.login(username.value, password.value)
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '登录失败，请检查账号或密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-sheet">
      <div class="brand-row">
        <BrandSeal :size="34" />
        <div>
          <h1 class="brand-name">NAI 画室</h1>
          <p class="brand-desc">邀请制 NovelAI 共享画室与 API 中转</p>
        </div>
      </div>

      <NForm label-placement="top" class="auth-form">
        <NFormItem label="用户名">
          <NInput
            v-model:value="username"
            placeholder="输入用户名"
            autocomplete="username"
            @keyup.enter="handleLogin"
          />
        </NFormItem>
        <NFormItem label="密码">
          <NInput
            v-model:value="password"
            type="password"
            show-password-on="click"
            placeholder="输入密码"
            autocomplete="current-password"
            @keyup.enter="handleLogin"
          />
        </NFormItem>

        <NButton type="primary" block size="large" :loading="loading" @click="handleLogin">
          登录进入画室
        </NButton>

        <div class="auth-foot">
          <span>已有邀请码？</span>
          <button type="button" class="link-btn" @click="router.push('/register')">注册新账号</button>
        </div>
      </NForm>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - 48px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.auth-sheet {
  width: 100%;
  max-width: 380px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  padding: 28px 26px;
  box-shadow: var(--shadow-plate);
}

.brand-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 20px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--border-subtle);
}

.brand-name {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-1);
  line-height: 1.25;
}

.brand-desc {
  margin-top: 2px;
  font-size: 12.5px;
  color: var(--text-3);
}

.auth-foot {
  margin-top: 16px;
  text-align: center;
  font-size: 12.5px;
  color: var(--text-3);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.link-btn {
  background: none;
  border: none;
  color: var(--text-1);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.link-btn:hover {
  color: var(--accent-primary);
}
</style>
