import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { GlobalThemeOverrides } from 'naive-ui'

export const useThemeStore = defineStore('theme', () => {
  const isDark = ref(localStorage.getItem('theme') !== 'light')

  function toggle() {
    isDark.value = !isDark.value
    localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
  }

  const darkOverrides: GlobalThemeOverrides = {
    common: {
      primaryColor: '#e5c165',
      primaryColorHover: '#f0d484',
      primaryColorPressed: '#c9a243',
      primaryColorSuppl: '#e5c165',
      infoColor: '#a78bfa',
      infoColorHover: '#c4b5fd',
      successColor: '#4ade80',
      warningColor: '#f5b942',
      errorColor: '#f87171',
      bodyColor: '#0b0d14',
      cardColor: '#131724',
      modalColor: '#161b2b',
      popoverColor: '#191f31',
      tableColor: '#131724',
      inputColor: '#0e111c',
      actionColor: '#1a2033',
      borderColor: 'rgba(148, 163, 210, 0.14)',
      dividerColor: 'rgba(148, 163, 210, 0.10)',
      hoverColor: 'rgba(229, 193, 101, 0.08)',
      textColorBase: '#eceef5',
      textColor1: '#eceef5',
      textColor2: '#b6bdd4',
      textColor3: '#7a839e',
      placeholderColor: '#545d78',
      borderRadius: '8px',
      fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
      fontFamilyMono: "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
    },
    Button: {
      textColorPrimary: '#0b0d14',
      textColorHoverPrimary: '#0b0d14',
      textColorPressedPrimary: '#0b0d14',
      textColorFocusPrimary: '#0b0d14',
    },
    Card: {
      borderColor: 'rgba(148, 163, 210, 0.12)',
      color: '#131724',
      borderRadius: '10px',
    },
    Input: {
      color: '#0e111c',
      border: '1px solid rgba(148, 163, 210, 0.16)',
      borderHover: '1px solid rgba(229, 193, 101, 0.45)',
      borderFocus: '1px solid #e5c165',
      boxShadowFocus: '0 0 0 2px rgba(229, 193, 101, 0.14)',
      colorFocus: '#0e111c',
      textColor: '#eceef5',
      placeholderColor: '#545d78',
    },
    Select: {
      peers: {
        InternalSelection: {
          color: '#0e111c',
          border: '1px solid rgba(148, 163, 210, 0.16)',
          borderHover: '1px solid rgba(229, 193, 101, 0.45)',
          borderActive: '1px solid #e5c165',
          textColor: '#eceef5',
        },
        InternalSelectMenu: {
          color: '#161b2b',
          optionColorActive: 'rgba(229, 193, 101, 0.14)',
          optionColorPending: 'rgba(148, 163, 210, 0.10)',
        },
      },
    },
    Slider: {
      fillColor: '#e5c165',
      fillColorHover: '#f0d484',
      railColor: 'rgba(148, 163, 210, 0.18)',
      railColorHover: 'rgba(148, 163, 210, 0.28)',
      handleColor: '#f5e1a4',
    },
    DataTable: {
      thColor: '#171c2c',
      tdColor: '#131724',
      tdColorHover: '#192033',
      borderColor: 'rgba(148, 163, 210, 0.08)',
      thTextColor: '#e5c165',
    },
    Tag: {
      borderRadius: '5px',
    },
    Tabs: {
      tabTextColorLine: '#7a839e',
      tabTextColorActiveLine: '#e5c165',
      tabTextColorHoverLine: '#f0d484',
      barColor: '#e5c165',
    },
  }

  const lightOverrides: GlobalThemeOverrides = {
    common: {
      primaryColor: '#9c7321',
      primaryColorHover: '#b8892c',
      primaryColorPressed: '#7d5b18',
      primaryColorSuppl: '#9c7321',
      infoColor: '#7c3aed',
      bodyColor: '#f5f4ef',
      cardColor: '#ffffff',
      modalColor: '#ffffff',
      popoverColor: '#ffffff',
      tableColor: '#ffffff',
      inputColor: '#faf9f5',
      actionColor: '#efede5',
      borderColor: 'rgba(30, 41, 59, 0.12)',
      dividerColor: 'rgba(30, 41, 59, 0.08)',
      hoverColor: 'rgba(156, 115, 33, 0.07)',
      textColorBase: '#181c26',
      textColor1: '#181c26',
      textColor2: '#475066',
      textColor3: '#747f99',
      placeholderColor: '#9ba3b5',
      borderRadius: '8px',
      fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
      fontFamilyMono: "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
    },
    Button: {
      textColorPrimary: '#ffffff',
      textColorHoverPrimary: '#ffffff',
      textColorPressedPrimary: '#ffffff',
    },
    Card: {
      borderColor: 'rgba(30, 41, 59, 0.10)',
      color: '#ffffff',
      borderRadius: '10px',
    },
    Input: {
      color: '#faf9f5',
      border: '1px solid rgba(30, 41, 59, 0.14)',
      borderHover: '1px solid #9c7321',
      borderFocus: '1px solid #9c7321',
      colorFocus: '#ffffff',
      textColor: '#181c26',
      placeholderColor: '#9ba3b5',
    },
    DataTable: {
      thColor: '#f5f3ec',
      tdColor: '#ffffff',
      borderColor: 'rgba(30, 41, 59, 0.07)',
      thTextColor: '#8a6419',
    },
    Tabs: {
      tabTextColorLine: '#747f99',
      tabTextColorActiveLine: '#9c7321',
      tabTextColorHoverLine: '#b8892c',
      barColor: '#9c7321',
    },
  }

  const themeOverrides = computed(() => (isDark.value ? darkOverrides : lightOverrides))

  return { isDark, toggle, themeOverrides }
})
