<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { NConfigProvider, NMessageProvider, darkTheme } from 'naive-ui'
import { useAuthStore } from './stores/auth'
import { useThemeStore } from './stores/theme'
import AppHeader from './components/layout/AppHeader.vue'

const auth = useAuthStore()
const theme = useThemeStore()

const naiveTheme = computed(() => theme.isDark ? darkTheme : null)

onMounted(async () => {
  if (auth.isLoggedIn) {
    await auth.fetchUser()
  }
})
</script>

<template>
  <NConfigProvider :theme="naiveTheme" :theme-overrides="theme.themeOverrides">
    <NMessageProvider>
      <div class="app-container" :class="{ light: !theme.isDark }">
        <AppHeader v-if="auth.isLoggedIn" />
        <main class="app-main">
          <router-view />
        </main>
      </div>
    </NMessageProvider>
  </NConfigProvider>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  min-height: 100vh;
  transition: background-color 0.3s, color 0.3s;
}

.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: #0c1820;
  color: #e8e4d9;
  transition: background-color 0.3s, color 0.3s;
}

.app-container.light {
  background: #f8f6f0;
  color: #1a2020;
}

.app-main {
  flex: 1;
  padding: 20px 24px;
  max-width: 1440px;
  margin: 0 auto;
  width: 100%;
}

::-webkit-scrollbar {
  width: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: #2a6e6e44;
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: #2a6e6e;
}
</style>
