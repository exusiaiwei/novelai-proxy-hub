<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { NConfigProvider, NMessageProvider, darkTheme } from 'naive-ui'
import { useRoute } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { useThemeStore } from './stores/theme'
import AppHeader from './components/layout/AppHeader.vue'

const auth = useAuthStore()
const theme = useThemeStore()
const route = useRoute()

const naiveTheme = computed(() => (theme.isDark ? darkTheme : null))
const isStudio = computed(() => route.name === 'generate')

onMounted(async () => {
  if (auth.isLoggedIn && !auth.initialized) {
    await auth.fetchUser()
  }
})
</script>

<template>
  <NConfigProvider :theme="naiveTheme" :theme-overrides="theme.themeOverrides">
    <NMessageProvider>
      <div class="app-shell" :class="{ light: !theme.isDark }">
        <AppHeader v-if="auth.isLoggedIn" />
        <main class="app-main" :class="{ 'studio-main': isStudio }">
          <router-view />
        </main>
      </div>
    </NMessageProvider>
  </NConfigProvider>
</template>

<style>
:root {
  --bg-base: #0b0d14;
  --bg-surface: #121622;
  --bg-elevated: #181d2e;
  --bg-input: #0d101a;
  --bg-canvas: #080a10;
  --border-subtle: rgba(148, 163, 210, 0.12);
  --border-strong: rgba(148, 163, 210, 0.24);
  --accent-gold: #e5c165;
  --accent-gold-dim: rgba(229, 193, 101, 0.14);
  --accent-vip: #a78bfa;
  --accent-vip-dim: rgba(167, 139, 250, 0.16);
  --text-1: #eceef5;
  --text-2: #aeb6cc;
  --text-3: #6f7894;
  --shadow-soft: 0 10px 30px rgba(0, 0, 0, 0.45);
}

.app-shell.light {
  --bg-base: #f5f4ef;
  --bg-surface: #ffffff;
  --bg-elevated: #f1efe8;
  --bg-input: #faf9f5;
  --bg-canvas: #ebe9e1;
  --border-subtle: rgba(30, 41, 59, 0.11);
  --border-strong: rgba(30, 41, 59, 0.22);
  --accent-gold: #9c7321;
  --accent-gold-dim: rgba(156, 115, 33, 0.11);
  --accent-vip: #7c3aed;
  --accent-vip-dim: rgba(124, 58, 237, 0.12);
  --text-1: #181c26;
  --text-2: #4b546b;
  --text-3: #78829c;
  --shadow-soft: 0 8px 24px rgba(15, 23, 42, 0.08);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: var(--bg-base);
  color: var(--text-1);
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}

.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-base);
  color: var(--text-1);
  transition: background-color 0.25s, color 0.25s;
}

.app-main {
  flex: 1;
  width: 100%;
  max-width: 1360px;
  margin: 0 auto;
  padding: 20px 24px;
}

.app-main.studio-main {
  max-width: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 52px);
  overflow: hidden;
}

@media (max-width: 960px) {
  .app-main.studio-main {
    height: auto;
    overflow: visible;
  }
}

::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: rgba(148, 163, 210, 0.22);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(229, 193, 101, 0.45);
}
</style>
