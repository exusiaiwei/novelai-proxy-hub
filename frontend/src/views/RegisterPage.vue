<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { NButton, NCheckbox, NForm, NFormItem, NInput, useMessage } from 'naive-ui'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import BrandSeal from '../components/layout/BrandSeal.vue'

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
    message.warning('请完整填写邀请码、用户名和密码')
    return
  }
  if (password.value !== confirmPassword.value) {
    message.error('两次输入的密码不一致')
    return
  }
  if (!agreeTos.value) {
    message.error('请先阅读并同意服务条款与隐私政策')
    return
  }
  loading.value = true
  try {
    await auth.register(username.value, password.value, inviteCode.value)
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '注册失败，请检查邀请码或用户名')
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
          <h1 class="brand-name">加入 NAI 画室</h1>
          <p class="brand-desc">仅限邀请注册 · VIP 邀请码自动开通 V5 额度</p>
        </div>
      </div>

      <NForm label-placement="top">
        <NFormItem label="邀请码">
          <NInput v-model:value="inviteCode" placeholder="输入邀请码（例如 VIP-xxxxxx）" />
        </NFormItem>
        <NFormItem label="用户名">
          <NInput v-model:value="username" placeholder="3–30 位字母、数字或下划线" autocomplete="username" />
        </NFormItem>
        <NFormItem label="密码">
          <NInput
            v-model:value="password"
            type="password"
            show-password-on="click"
            placeholder="至少 6 位字符"
            autocomplete="new-password"
          />
        </NFormItem>
        <NFormItem label="确认密码">
          <NInput
            v-model:value="confirmPassword"
            type="password"
            show-password-on="click"
            placeholder="再次输入密码"
            autocomplete="new-password"
            @keyup.enter="handleRegister"
          />
        </NFormItem>
        <NFormItem>
          <NCheckbox v-model:checked="agreeTos">
            我已阅读并同意
            <a href="/terms" target="_blank" class="legal-link">服务条款</a>
            与
            <a href="/privacy" target="_blank" class="legal-link">隐私政策</a>
          </NCheckbox>
        </NFormItem>

        <NButton
          type="primary"
          block
          size="large"
          :loading="loading"
          :disabled="!agreeTos"
          @click="handleRegister"
        >
          创建账号
        </NButton>

        <div class="auth-foot">
          <span>已有账号？</span>
          <button type="button" class="link-btn" @click="router.push('/login')">返回登录</button>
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
  max-width: 400px;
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
  padding-bottom: 18px;
  margin-bottom: 18px;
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

.legal-link {
  color: var(--accent-primary-text);
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
