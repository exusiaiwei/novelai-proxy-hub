<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { NConfigProvider, NMessageProvider, darkTheme, lightTheme, zhCN, dateZhCN } from 'naive-ui'
import { useRoute } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { useThemeStore } from './stores/theme'
import AppHeader from './components/layout/AppHeader.vue'

const auth = useAuthStore()
const theme = useThemeStore()
const route = useRoute()

const naiveTheme = computed(() => (theme.isDark ? darkTheme : lightTheme))
const isStudio = computed(() => route.name === 'generate')

onMounted(async () => {
  if (auth.isLoggedIn && !auth.initialized) {
    await auth.fetchUser()
  }
})
</script>

<template>
  <NConfigProvider
    :theme="naiveTheme"
    :theme-overrides="theme.themeOverrides"
    :locale="zhCN"
    :date-locale="dateZhCN"
  >
    <NMessageProvider>
      <div class="app-shell" :class="{ light: !theme.isDark, 'studio-shell': isStudio }">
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
  --bg-stage: #11100f;
  --bg-base: #161514;
  --bg-surface: #1b1a18;
  --bg-elevated: #24221f;
  --bg-input: #131210;
  --plate-bg: #171614;
  --plate-glow: radial-gradient(ellipse at 50% 45%, rgba(241, 237, 228, 0.048) 0%, rgba(241, 237, 228, 0.008) 68%, transparent 100%);
  --plate-shadow: inset 0 0 0 1px rgba(241, 237, 228, 0.06), 0 14px 36px rgba(0, 0, 0, 0.38);
  --overlay-scrim: rgba(17, 16, 15, 0.78);
  --border-subtle: rgba(241, 237, 228, 0.09);
  --border-strong: rgba(241, 237, 228, 0.2);
  --accent-primary: #d94e3b;
  --accent-primary-fill: #ce4532;
  --accent-primary-fill-hover: #ba3b29;
  --accent-primary-hover: #e45d4a;
  --accent-primary-text: #eb6b58;
  --accent-primary-tint: rgba(217, 78, 59, 0.15);
  --accent-secondary: #4c7ef3;
  --accent-secondary-text: #6a97f7;
  --accent-secondary-tint: rgba(76, 126, 243, 0.15);
  --state-ok: #52b788;
  --state-warn: #dca03a;
  --state-err: #eb6b58;
  --text-1: #f1ede4;
  --text-2: #b8b1a6;
  --text-3: #969086;
  --font-sans: "IBM Plex Sans", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  --shadow-plate: 0 18px 48px rgba(0, 0, 0, 0.52);
  --shadow-popover: 0 12px 32px rgba(0, 0, 0, 0.44);
}

:root.light,
.app-shell.light {
  --bg-stage: #ebe7de;
  --bg-base: #f5f2eb;
  --bg-surface: #fbf9f4;
  --bg-elevated: #eeebe2;
  --bg-input: #ffffff;
  --plate-bg: #fdfcf8;
  --plate-glow: linear-gradient(180deg, rgba(255, 255, 255, 0.52) 0%, rgba(253, 252, 248, 0.94) 100%);
  --plate-shadow: 0 2px 8px rgba(31, 29, 26, 0.08), 0 12px 28px rgba(31, 29, 26, 0.06);
  --overlay-scrim: rgba(235, 231, 222, 0.84);
  --border-subtle: rgba(31, 29, 26, 0.15);
  --border-strong: rgba(31, 29, 26, 0.3);
  --accent-primary: #c5412f;
  --accent-primary-fill: #c5412f;
  --accent-primary-fill-hover: #b23726;
  --accent-primary-hover: #b23726;
  --accent-primary-text: #c5412f;
  --accent-primary-tint: rgba(197, 65, 47, 0.11);
  --accent-secondary: #3564d4;
  --accent-secondary-text: #2e5fd1;
  --accent-secondary-tint: rgba(53, 100, 212, 0.11);
  --state-ok: #247a52;
  --state-warn: #945f0c;
  --state-err: #c23633;
  --text-1: #1f1d1a;
  --text-2: #46413b;
  --text-3: #635d54;
  --shadow-plate: 0 14px 36px rgba(31, 29, 26, 0.12);
  --shadow-popover: 0 10px 28px rgba(31, 29, 26, 0.12);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

::selection {
  background: var(--accent-primary-tint);
  color: var(--text-1);
}

body {
  font-family: var(--font-sans);
  background: var(--bg-base);
  color: var(--text-1);
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

:focus-visible {
  outline: 1.5px solid var(--accent-primary);
  outline-offset: 2px;
}

.tabular {
  font-variant-numeric: tabular-nums;
}

.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-base);
  color: var(--text-1);
  transition: background-color 0.2s ease, color 0.2s ease;
}

.app-shell.studio-shell {
  height: 100vh;
  overflow: hidden;
}

.app-main {
  flex: 1;
  width: 100%;
  max-width: 1320px;
  margin: 0 auto;
  padding: 24px 28px;
}

.app-main.studio-main {
  max-width: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

@media (max-width: 960px) {
  .app-shell.studio-shell {
    height: 100dvh;
    overflow: hidden;
  }
  .app-main {
    padding: 16px;
  }
  .app-main.studio-main {
    padding: 0;
    flex: 1;
    min-height: 0;
    overflow: hidden;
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
  background: var(--border-strong);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: var(--text-3);
}
</style>
