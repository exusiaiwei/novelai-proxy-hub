import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import type { GlobalThemeOverrides } from 'naive-ui'

const STUDIO_SANS =
  '"IBM Plex Sans", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif'
const STUDIO_MONO = '"IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace'

export const useThemeStore = defineStore('theme', () => {
  const isDark = ref(localStorage.getItem('theme') !== 'light')

  function applyRootClass(dark: boolean) {
    if (typeof document !== 'undefined') {
      document.documentElement.classList.toggle('light', !dark)
    }
  }

  applyRootClass(isDark.value)
  watch(isDark, (dark) => {
    applyRootClass(dark)
  })

  function toggle() {
    isDark.value = !isDark.value
    localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
  }

  const darkOverrides: GlobalThemeOverrides = {
    common: {
      primaryColor: '#ce4532',
      primaryColorHover: '#ba3b29',
      primaryColorPressed: '#a43222',
      primaryColorSuppl: '#ce4532',
      infoColor: '#4c7ef3',
      infoColorHover: '#6390f5',
      successColor: '#52b788',
      warningColor: '#dca03a',
      errorColor: '#eb6b58',
      bodyColor: '#161514',
      cardColor: '#1b1a18',
      modalColor: '#1f1e1c',
      popoverColor: '#24221f',
      tableColor: '#1b1a18',
      inputColor: '#131210',
      actionColor: '#24221f',
      borderColor: 'rgba(241, 237, 228, 0.11)',
      dividerColor: 'rgba(241, 237, 228, 0.08)',
      hoverColor: 'rgba(241, 237, 228, 0.06)',
      textColorBase: '#f1ede4',
      textColor1: '#f1ede4',
      textColor2: '#b8b1a6',
      textColor3: '#969086',
      placeholderColor: '#8f897f',
      borderRadius: '5px',
      fontFamily: STUDIO_SANS,
      fontFamilyMono: STUDIO_MONO,
    },
    Button: {
      textColorPrimary: '#ffffff',
      textColorHoverPrimary: '#ffffff',
      textColorPressedPrimary: '#ffffff',
      textColorFocusPrimary: '#ffffff',
      textColorDisabledPrimary: '#dcd6cc',
      colorDisabledPrimary: '#3c2a26',
      borderDisabledPrimary: '1px solid rgba(220, 214, 204, 0.22)',
      opacityDisabled: '1',
      borderRadiusSmall: '5px',
      borderRadiusMedium: '5px',
      borderRadiusLarge: '5px',
    },
    Card: {
      borderColor: 'rgba(241, 237, 228, 0.09)',
      color: '#1b1a18',
      borderRadius: '6px',
    },
    Input: {
      color: '#131210',
      colorFocus: '#131210',
      border: '1px solid rgba(241, 237, 228, 0.12)',
      borderHover: '1px solid rgba(241, 237, 228, 0.24)',
      borderFocus: '1px solid #d94e3b',
      boxShadowFocus: '0 0 0 2px rgba(217, 78, 59, 0.18)',
      textColor: '#f1ede4',
      placeholderColor: '#8f897f',
      caretColor: '#d94e3b',
    },
    Select: {
      peers: {
        InternalSelection: {
          color: '#131210',
          colorActive: '#131210',
          border: '1px solid rgba(241, 237, 228, 0.12)',
          borderHover: '1px solid rgba(241, 237, 228, 0.24)',
          borderActive: '1px solid #d94e3b',
          borderFocus: '1px solid #d94e3b',
          boxShadowFocus: '0 0 0 2px rgba(217, 78, 59, 0.18)',
          textColor: '#f1ede4',
          placeholderColor: '#8f897f',
          arrowColor: '#969086',
        },
        InternalSelectMenu: {
          color: '#22201d',
          optionColorActive: 'rgba(217, 78, 59, 0.16)',
          optionColorPending: 'rgba(241, 237, 228, 0.06)',
          optionTextColor: '#f1ede4',
          optionTextColorActive: '#f1ede4',
        },
      },
    },
    Slider: {
      fillColor: '#d94e3b',
      fillColorHover: '#e45d4a',
      railColor: 'rgba(241, 237, 228, 0.14)',
      railColorHover: 'rgba(241, 237, 228, 0.22)',
      handleColor: '#f1ede4',
      handleSize: '12px',
      railHeight: '3px',
    },
    Switch: {
      railColorActive: '#d94e3b',
      railColor: 'rgba(241, 237, 228, 0.16)',
    },
    DataTable: {
      thColor: '#211f1d',
      tdColor: '#1b1a18',
      tdColorHover: '#22201d',
      borderColor: 'rgba(241, 237, 228, 0.08)',
      thTextColor: '#b8b1a6',
      thFontWeight: '600',
    },
    Tabs: {
      tabTextColorLine: '#969086',
      tabTextColorActiveLine: '#f1ede4',
      tabTextColorHoverLine: '#f1ede4',
      barColor: '#d94e3b',
    },
    Tag: {
      borderRadius: '4px',
    },
  }

  const lightOverrides: GlobalThemeOverrides = {
    common: {
      primaryColor: '#c5412f',
      primaryColorHover: '#b23726',
      primaryColorPressed: '#9c2e1f',
      primaryColorSuppl: '#c5412f',
      infoColor: '#2e5fd1',
      successColor: '#247a52',
      warningColor: '#945f0c',
      errorColor: '#c23633',
      bodyColor: '#f5f2eb',
      cardColor: '#fbf9f4',
      modalColor: '#fbf9f4',
      popoverColor: '#ffffff',
      tableColor: '#fbf9f4',
      inputColor: '#ffffff',
      actionColor: '#eeebe2',
      borderColor: 'rgba(31, 29, 26, 0.16)',
      dividerColor: 'rgba(31, 29, 26, 0.11)',
      hoverColor: 'rgba(31, 29, 26, 0.05)',
      textColorBase: '#1f1d1a',
      textColor1: '#1f1d1a',
      textColor2: '#46413b',
      textColor3: '#635d54',
      placeholderColor: '#6b655c',
      borderRadius: '5px',
      fontFamily: STUDIO_SANS,
      fontFamilyMono: STUDIO_MONO,
    },
    Button: {
      textColorPrimary: '#ffffff',
      textColorHoverPrimary: '#ffffff',
      textColorPressedPrimary: '#ffffff',
      textColorFocusPrimary: '#ffffff',
      textColorDisabledPrimary: '#4a443d',
      colorDisabledPrimary: '#dfd9ce',
      borderDisabledPrimary: '1px solid rgba(31, 29, 26, 0.16)',
      opacityDisabled: '1',
      borderRadiusSmall: '5px',
      borderRadiusMedium: '5px',
      borderRadiusLarge: '5px',
    },
    Card: {
      borderColor: 'rgba(31, 29, 26, 0.12)',
      color: '#fbf9f4',
      borderRadius: '6px',
    },
    Input: {
      color: '#ffffff',
      colorFocus: '#ffffff',
      border: '1px solid rgba(31, 29, 26, 0.18)',
      borderHover: '1px solid rgba(31, 29, 26, 0.34)',
      borderFocus: '1px solid #c5412f',
      boxShadowFocus: '0 0 0 2px rgba(197, 65, 47, 0.14)',
      textColor: '#1f1d1a',
      placeholderColor: '#6b655c',
      caretColor: '#c5412f',
    },
    Select: {
      peers: {
        InternalSelection: {
          color: '#ffffff',
          colorActive: '#ffffff',
          border: '1px solid rgba(31, 29, 26, 0.18)',
          borderHover: '1px solid rgba(31, 29, 26, 0.34)',
          borderActive: '1px solid #c5412f',
          borderFocus: '1px solid #c5412f',
          boxShadowFocus: '0 0 0 2px rgba(197, 65, 47, 0.14)',
          textColor: '#1f1d1a',
          placeholderColor: '#6b655c',
          arrowColor: '#524d46',
        },
        InternalSelectMenu: {
          color: '#ffffff',
          optionColorActive: 'rgba(197, 65, 47, 0.10)',
          optionColorPending: 'rgba(31, 29, 26, 0.05)',
          optionTextColor: '#1f1d1a',
          optionTextColorActive: '#c5412f',
        },
      },
    },
    Slider: {
      fillColor: '#c5412f',
      fillColorHover: '#b23726',
      railColor: 'rgba(31, 29, 26, 0.16)',
      railColorHover: 'rgba(31, 29, 26, 0.24)',
      handleColor: '#ffffff',
      handleSize: '12px',
      railHeight: '3px',
    },
    Switch: {
      railColorActive: '#c5412f',
      railColor: 'rgba(31, 29, 26, 0.22)',
    },
    DataTable: {
      thColor: '#eeebe2',
      tdColor: '#fbf9f4',
      tdColorHover: '#f2efe6',
      borderColor: 'rgba(31, 29, 26, 0.09)',
      thTextColor: '#46413b',
      thFontWeight: '600',
    },
    Tabs: {
      tabTextColorLine: '#635d54',
      tabTextColorActiveLine: '#1f1d1a',
      tabTextColorHoverLine: '#1f1d1a',
      barColor: '#c5412f',
    },
    Tag: {
      borderRadius: '4px',
    },
  }

  const themeOverrides = computed(() => (isDark.value ? darkOverrides : lightOverrides))

  return { isDark, toggle, themeOverrides }
})
