<script setup lang="ts">
import { NButton, NSpace, NTag } from 'naive-ui'
import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const theme = useThemeStore()
const router = useRouter()
</script>

<template>
  <header class="app-header" :class="{ light: !theme.isDark }">
    <div class="header-left" @click="router.push('/')">
      <div class="logo-mark"></div>
      <span class="logo-text">NAI Site</span>
    </div>
    <div class="header-right">
      <NSpace align="center" :size="12">
        <span class="user-name">{{ auth.user?.username }}</span>
        <NTag
          :type="auth.quotaRemaining > 0 ? 'success' : 'error'"
          size="small"
          round
          :bordered="false"
        >
          {{ auth.quotaRemaining }} / {{ auth.user?.quota_daily }}
        </NTag>
        <button class="theme-btn" @click="theme.toggle()" :title="theme.isDark ? 'Switch to light' : 'Switch to dark'">
          <svg v-if="theme.isDark" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
          </svg>
          <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
          </svg>
        </button>
        <NButton size="small" quaternary class="nav-btn" @click="router.push('/dashboard')">
          Dashboard
        </NButton>
        <NButton v-if="auth.isAdmin" size="small" quaternary class="nav-btn" @click="router.push('/admin')">
          Admin
        </NButton>
        <NButton size="small" quaternary class="nav-btn" @click="auth.logout()">
          Logout
        </NButton>
      </NSpace>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 24px;
  background: linear-gradient(135deg, #0e1f28 0%, #143f45 100%);
  border-bottom: 1px solid #2a6e6e33;
  transition: background 0.3s, border-color 0.3s;
}

.app-header.light {
  background: linear-gradient(135deg, #f8f6f0 0%, #f0ede4 100%);
  border-bottom-color: #d4ceb844;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}

.logo-mark {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: linear-gradient(135deg, #b89838, #e0c850);
}

.logo-text {
  font-size: 17px;
  font-weight: 700;
  background: linear-gradient(90deg, #dfca4f, #b89838);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.light .logo-text {
  background: linear-gradient(90deg, #9a7e2a, #7a6420);
  -webkit-background-clip: text;
  background-clip: text;
}

.user-name {
  font-size: 13px;
  color: #8a8570;
}

.theme-btn {
  background: none;
  border: 1px solid #2a6e6e44;
  color: #8a8570;
  padding: 4px 6px;
  border-radius: 6px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  transition: all 0.2s;
}

.theme-btn:hover {
  border-color: #b89838;
  color: #dfca4f;
}

.light .theme-btn {
  border-color: #d4ceb8;
  color: #6a7a6a;
}
.light .theme-btn:hover {
  border-color: #9a7e2a;
  color: #9a7e2a;
}

.nav-btn {
  color: #8a8570 !important;
  font-size: 13px;
}
.nav-btn:hover {
  color: #dfca4f !important;
}

.light .nav-btn {
  color: #6a7a6a !important;
}
.light .nav-btn:hover {
  color: #9a7e2a !important;
}
</style>
