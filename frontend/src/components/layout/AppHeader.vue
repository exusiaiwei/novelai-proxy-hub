<script setup lang="ts">
import { NTooltip } from 'naive-ui'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'

const auth = useAuthStore()
const theme = useThemeStore()
const router = useRouter()
const route = useRoute()
</script>

<template>
  <header class="studio-header">
    <div class="header-left">
      <button class="brand" @click="router.push('/')">
        <span class="brand-emblem">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2L12 2Z" fill="currentColor" />
          </svg>
        </span>
        <span class="brand-title">NAI Studio</span>
      </button>

      <nav class="header-nav">
        <button
          class="nav-pill"
          :class="{ active: route.name === 'generate' }"
          @click="router.push('/')"
        >
          Studio
        </button>
        <button
          class="nav-pill"
          :class="{ active: route.name === 'dashboard' }"
          @click="router.push('/dashboard')"
        >
          Dashboard
        </button>
        <button
          v-if="auth.isAdmin"
          class="nav-pill"
          :class="{ active: route.name === 'admin' }"
          @click="router.push('/admin')"
        >
          Admin
        </button>
      </nav>
    </div>

    <div class="header-right">
      <div class="quota-strip" v-if="auth.user">
        <NTooltip trigger="hover">
          <template #trigger>
            <span class="quota-pill" :class="{ empty: auth.quotaRemaining <= 0 }">
              <span class="pill-label">Free</span>
              <span class="pill-val">{{ auth.quotaRemaining }}/{{ auth.user.quota_daily }}</span>
            </span>
          </template>
          Standard V3 / V4 / V4.5 daily free quota remaining
        </NTooltip>

        <NTooltip v-if="auth.isVip" trigger="hover">
          <template #trigger>
            <span class="quota-pill vip" :class="{ empty: auth.v5DailyRemaining <= 0 && !auth.isAdmin }">
              <span class="vip-star">✦</span>
              <span class="pill-label">V5</span>
              <span class="pill-val">
                {{ auth.isAdmin ? '∞' : `${auth.v5DailyRemaining}/${auth.user.v5_quota_daily}` }}
              </span>
            </span>
          </template>
          <div v-if="auth.isAdmin">Admin — Unlimited VIP V5 access</div>
          <div v-else>
            VIP V5 Today: {{ auth.v5DailyRemaining }} / {{ auth.user.v5_quota_daily }}
            <br />
            <span v-if="auth.user.v5_quota_weekly > 0">
              This Week: {{ Math.max(0, auth.user.v5_quota_weekly - auth.user.v5_used_week) }} / {{ auth.user.v5_quota_weekly }}
            </span>
          </div>
        </NTooltip>

        <NTooltip v-if="auth.user.anlas_monthly > 0" trigger="hover">
          <template #trigger>
            <span class="quota-pill anlas">
              <span class="pill-label">⚡</span>
              <span class="pill-val">{{ auth.anlasRemaining }}</span>
            </span>
          </template>
          Monthly Anlas remaining: {{ auth.anlasRemaining }} / {{ auth.user.anlas_monthly }}
        </NTooltip>
      </div>

      <span class="user-chip" v-if="auth.user">
        {{ auth.user.username }}
        <span v-if="auth.isVip" class="vip-chip-badge">VIP</span>
      </span>

      <button
        class="icon-action"
        @click="theme.toggle()"
        :title="theme.isDark ? 'Switch to light theme' : 'Switch to darkroom theme'"
      >
        <svg v-if="theme.isDark" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <circle cx="12" cy="12" r="5" />
          <line x1="12" y1="1" x2="12" y2="3" />
          <line x1="12" y1="21" x2="12" y2="23" />
          <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
          <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
          <line x1="1" y1="12" x2="3" y2="12" />
          <line x1="21" y1="12" x2="23" y2="12" />
          <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
          <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
        </svg>
        <svg v-else width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
        </svg>
      </button>

      <button class="logout-btn" @click="auth.logout()">Logout</button>
    </div>
  </header>
</template>

<style scoped>
.studio-header {
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 18px;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-subtle);
  flex-shrink: 0;
  gap: 12px;
}

.header-left,
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: none;
  border: none;
  cursor: pointer;
  padding: 4px 6px 4px 0;
}

.brand-emblem {
  width: 26px;
  height: 26px;
  border-radius: 7px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #e5c165 0%, #c9973b 100%);
  color: #0b0d14;
  box-shadow: 0 2px 10px rgba(229, 193, 101, 0.28);
}

.brand-title {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.2px;
  color: var(--text-1);
}

.header-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: 6px;
  padding-left: 12px;
  border-left: 1px solid var(--border-subtle);
}

.nav-pill {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 13px;
  font-weight: 500;
  padding: 5px 11px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
}

.nav-pill:hover {
  color: var(--text-1);
  background: var(--bg-elevated);
}

.nav-pill.active {
  color: var(--accent-gold);
  background: var(--accent-gold-dim);
}

.quota-strip {
  display: flex;
  align-items: center;
  gap: 6px;
}

.quota-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-family: var(--n-font-family-mono, monospace);
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
}

.quota-pill.empty {
  border-color: rgba(248, 113, 113, 0.4);
  color: #f87171;
}

.quota-pill.vip {
  background: linear-gradient(135deg, rgba(167, 139, 250, 0.16), rgba(229, 193, 101, 0.14));
  border-color: rgba(167, 139, 250, 0.42);
  color: var(--text-1);
}

.vip-star {
  color: var(--accent-vip);
  font-size: 11px;
}

.quota-pill.anlas {
  background: var(--accent-gold-dim);
  border-color: rgba(229, 193, 101, 0.35);
  color: var(--accent-gold);
}

.pill-label {
  opacity: 0.78;
}

.pill-val {
  font-weight: 600;
}

.user-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--text-2);
  padding-left: 6px;
  border-left: 1px solid var(--border-subtle);
}

.vip-chip-badge {
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.6px;
  padding: 1px 5px;
  border-radius: 4px;
  background: linear-gradient(135deg, #a78bfa, #e5c165);
  color: #0b0d14;
}

.icon-action {
  width: 30px;
  height: 30px;
  border-radius: 7px;
  border: 1px solid var(--border-subtle);
  background: transparent;
  color: var(--text-3);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s;
}

.icon-action:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.logout-btn {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: color 0.15s;
}

.logout-btn:hover {
  color: #f87171;
}

@media (max-width: 768px) {
  .studio-header {
    padding: 0 10px;
  }
  .brand-title,
  .user-chip {
    display: none;
  }
  .header-nav {
    margin-left: 0;
    padding-left: 6px;
  }
}
</style>
