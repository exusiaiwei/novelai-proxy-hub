<script setup lang="ts">
import { NTooltip } from 'naive-ui'
import { LogOut, Moon, Sun } from '@lucide/vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'
import BrandSeal from './BrandSeal.vue'

const auth = useAuthStore()
const theme = useThemeStore()
const router = useRouter()
const route = useRoute()
</script>

<template>
  <header class="studio-header">
    <div class="header-left">
      <button type="button" class="brand" @click="router.push('/')">
        <BrandSeal :size="20" />
        <span class="brand-title">NAI 画室</span>
      </button>

      <nav class="header-nav" aria-label="主导航">
        <button
          type="button"
          class="nav-item"
          :class="{ active: route.name === 'generate' }"
          @click="router.push('/')"
        >
          <span class="nav-full">画室工作台</span>
          <span class="nav-short">画室</span>
        </button>
        <button
          type="button"
          class="nav-item"
          :class="{ active: route.name === 'dashboard' }"
          @click="router.push('/dashboard')"
        >
          <span class="nav-full">额度与接口</span>
          <span class="nav-short">额度</span>
        </button>
        <button
          v-if="auth.isAdmin"
          type="button"
          class="nav-item"
          :class="{ active: route.name === 'admin' }"
          @click="router.push('/admin')"
        >
          <span class="nav-full">后台管理</span>
          <span class="nav-short">后台</span>
        </button>
      </nav>
    </div>

    <div class="header-right">
      <div class="quota-readout tabular" v-if="auth.user">
        <NTooltip trigger="hover">
          <template #trigger>
            <span class="readout-item" :class="{ depleted: auth.quotaRemaining <= 0 }">
              <span class="readout-label">普通</span>
              <span class="readout-val">{{ auth.quotaRemaining }}/{{ auth.user.quota_daily }}</span>
            </span>
          </template>
          V3 / V4 / V4.5 每日免费剩余额度
        </NTooltip>

        <NTooltip v-if="auth.isVip" trigger="hover">
          <template #trigger>
            <span class="readout-item v5" :class="{ depleted: auth.v5DailyRemaining <= 0 && !auth.isAdmin }">
              <span class="readout-label">V5</span>
              <span class="readout-val">
                {{ auth.isAdmin ? '不限' : `${auth.v5DailyRemaining}/${auth.user.v5_quota_daily}` }}
              </span>
            </span>
          </template>
          <div v-if="auth.isAdmin">管理员账号 · V5 无限制</div>
          <div v-else>
            VIP V5 今日剩余：{{ auth.v5DailyRemaining }} / {{ auth.user.v5_quota_daily }}
            <template v-if="auth.user.v5_quota_weekly > 0">
              <br />
              本周剩余：{{ Math.max(0, auth.user.v5_quota_weekly - auth.user.v5_used_week) }} / {{ auth.user.v5_quota_weekly }}
            </template>
          </div>
        </NTooltip>

        <NTooltip v-if="auth.user.anlas_monthly > 0" trigger="hover">
          <template #trigger>
            <span class="readout-item">
              <span class="readout-label">Anlas</span>
              <span class="readout-val">{{ auth.anlasRemaining }}</span>
            </span>
          </template>
          本月可用 Anlas：{{ auth.anlasRemaining }} / {{ auth.user.anlas_monthly }}
        </NTooltip>
      </div>

      <span class="header-sep" aria-hidden="true" />

      <span class="user-name" v-if="auth.user">
        {{ auth.user.username }}
        <span v-if="auth.isVip" class="vip-stamp">VIP</span>
      </span>

      <div class="header-actions">
        <button
          type="button"
          class="icon-btn"
          :title="theme.isDark ? '切换为原画纸白' : '切换为暗房原画台'"
          :aria-label="theme.isDark ? '切换亮色主题' : '切换暗色主题'"
          @click="theme.toggle()"
        >
          <Sun v-if="theme.isDark" :size="15" :stroke-width="1.6" />
          <Moon v-else :size="15" :stroke-width="1.6" />
        </button>

        <button
          type="button"
          class="icon-btn logout"
          title="退出登录"
          aria-label="退出登录"
          @click="auth.logout()"
        >
          <LogOut :size="15" :stroke-width="1.6" />
        </button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.studio-header {
  height: 46px;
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
  gap: 14px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 4px 2px 0;
  color: var(--text-1);
}

.brand-title {
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.header-nav {
  display: flex;
  align-items: center;
  height: 46px;
  gap: 4px;
  margin-left: 8px;
}

.nav-short {
  display: none;
}

.nav-item {
  height: 46px;
  padding: 0 10px;
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-3);
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: color 0.15s ease, border-color 0.15s ease;
}

.nav-item:hover {
  color: var(--text-1);
}

.nav-item.active {
  color: var(--text-1);
  border-bottom-color: var(--accent-primary);
}

.quota-readout {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 12px;
  color: var(--text-2);
}

.readout-item {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
}

.readout-label {
  color: var(--text-3);
  font-size: 11.5px;
}

.readout-val {
  font-family: var(--font-mono);
  font-weight: 600;
  color: var(--text-1);
}

.readout-item.v5 .readout-label,
.readout-item.v5 .readout-val {
  color: var(--accent-primary-text);
}

.readout-item.depleted .readout-val {
  color: var(--state-err);
}

.header-sep {
  width: 1px;
  height: 16px;
  background: var(--border-subtle);
}

.user-name {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-2);
}

.vip-stamp {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.04em;
  padding: 1px 5px;
  border-radius: 3px;
  border: 1px solid var(--accent-primary-text);
  color: var(--accent-primary-text);
  line-height: 1.3;
}

.header-actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.icon-btn {
  width: 28px;
  height: 28px;
  border-radius: 5px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-3);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: color 0.15s ease, background-color 0.15s ease, border-color 0.15s ease;
}

.icon-btn:hover {
  color: var(--text-1);
  background: var(--bg-elevated);
  border-color: var(--border-subtle);
}

.icon-btn.logout:hover {
  color: var(--state-err);
}

@media (max-width: 768px) {
  .studio-header {
    height: auto;
    flex-wrap: wrap;
    padding: 0 12px;
    gap: 0;
  }
  .header-left {
    order: 1;
    gap: 6px;
  }
  .header-right {
    display: contents;
  }
  .header-actions {
    order: 2;
    margin-left: auto;
    gap: 4px;
  }
  .brand-title,
  .user-name,
  .header-sep {
    display: none;
  }
  .header-nav {
    margin-left: 2px;
    height: 42px;
  }
  .nav-item {
    height: 42px;
    padding: 0 8px;
    font-size: 12.5px;
  }
  .nav-full {
    display: none;
  }
  .nav-short {
    display: inline;
  }
  .quota-readout {
    order: 3;
    flex-basis: 100%;
    padding: 5px 0 7px;
    border-top: 1px solid var(--border-subtle);
    gap: 12px;
    font-size: 11.5px;
    justify-content: flex-start;
  }
}
</style>
