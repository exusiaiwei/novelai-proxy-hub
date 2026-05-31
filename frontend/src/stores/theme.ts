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
      primaryColor: '#b89838',
      primaryColorHover: '#dfca4f',
      primaryColorPressed: '#9a7e2a',
      primaryColorSuppl: '#e0c850',
      bodyColor: '#0c1820',
      cardColor: '#112a32',
      modalColor: '#112a32',
      popoverColor: '#143f45',
      tableColor: '#112a32',
      inputColor: '#0e2028',
      actionColor: '#143f45',
      borderColor: '#2a6e6e44',
      dividerColor: '#2a6e6e33',
      hoverColor: '#143f45',
      textColorBase: '#e8e4d9',
      textColor1: '#e8e4d9',
      textColor2: '#c4bfa8',
      textColor3: '#8a8570',
      placeholderColor: '#5a6e5a',
      borderRadius: '8px',
    },
    Button: {
      textColorPrimary: '#0c1820',
      textColorHoverPrimary: '#0c1820',
      textColorPressedPrimary: '#0c1820',
    },
    Card: {
      borderColor: '#2a6e6e33',
      color: '#112a32',
    },
    Input: {
      color: '#0e2028',
      border: '1px solid #2a6e6e44',
      borderHover: '1px solid #2a6e6e',
      borderFocus: '1px solid #b89838',
      colorFocus: '#0e2028',
      textColor: '#e8e4d9',
      placeholderColor: '#5a6e5a',
    },
    DataTable: {
      thColor: '#143f45',
      tdColor: '#112a32',
      borderColor: '#2a6e6e22',
      thTextColor: '#dfca4f',
    },
    Tag: {
      borderRadius: '4px',
    },
    Tabs: {
      tabTextColorLine: '#8a8570',
      tabTextColorActiveLine: '#dfca4f',
      tabTextColorHoverLine: '#b89838',
      barColor: '#b89838',
    },
  }

  const lightOverrides: GlobalThemeOverrides = {
    common: {
      primaryColor: '#9a7e2a',
      primaryColorHover: '#b89838',
      primaryColorPressed: '#7a6420',
      primaryColorSuppl: '#b89838',
      bodyColor: '#f8f6f0',
      cardColor: '#ffffff',
      modalColor: '#ffffff',
      popoverColor: '#ffffff',
      tableColor: '#ffffff',
      inputColor: '#fafaf7',
      actionColor: '#f0ede4',
      borderColor: '#d4ceb8',
      dividerColor: '#e8e4d9',
      hoverColor: '#f5f2ea',
      textColorBase: '#1a2020',
      textColor1: '#1a2020',
      textColor2: '#3a4a3a',
      textColor3: '#6a7a6a',
      placeholderColor: '#9aa09a',
      borderRadius: '8px',
    },
    Button: {
      textColorPrimary: '#ffffff',
      textColorHoverPrimary: '#ffffff',
      textColorPressedPrimary: '#ffffff',
    },
    Card: {
      borderColor: '#d4ceb844',
      color: '#ffffff',
    },
    Input: {
      color: '#fafaf7',
      border: '1px solid #d4ceb8',
      borderHover: '1px solid #9a7e2a',
      borderFocus: '1px solid #9a7e2a',
      colorFocus: '#fafaf7',
      textColor: '#1a2020',
      placeholderColor: '#9aa09a',
    },
    DataTable: {
      thColor: '#f5f2ea',
      tdColor: '#ffffff',
      borderColor: '#e8e4d922',
      thTextColor: '#9a7e2a',
    },
    Tag: {
      borderRadius: '4px',
    },
    Tabs: {
      tabTextColorLine: '#6a7a6a',
      tabTextColorActiveLine: '#9a7e2a',
      tabTextColorHoverLine: '#b89838',
      barColor: '#9a7e2a',
    },
  }

  const themeOverrides = computed(() => isDark.value ? darkOverrides : lightOverrides)

  return { isDark, toggle, themeOverrides }
})
