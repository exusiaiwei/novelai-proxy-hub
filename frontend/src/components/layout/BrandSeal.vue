<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: number
  }>(),
  { size: 22 }
)
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    class="hanko-seal"
    aria-hidden="true"
  >
    <rect
      x="1.5"
      y="1.5"
      width="21"
      height="21"
      rx="2.5"
      stroke="currentColor"
      stroke-width="1.6"
    />
    <line
      x1="5.5"
      y1="6.25"
      x2="18.5"
      y2="6.25"
      stroke="currentColor"
      stroke-width="1.5"
      stroke-linecap="square"
    />
    <rect
      x="8.25"
      y="9"
      width="7.5"
      height="6.25"
      stroke="currentColor"
      stroke-width="1.35"
    />
    <line
      x1="12"
      y1="6.25"
      x2="12"
      y2="15.25"
      stroke="currentColor"
      stroke-width="1.35"
    />
    <line
      x1="8.25"
      y1="12.125"
      x2="15.75"
      y2="12.125"
      stroke="currentColor"
      stroke-width="1.2"
    />
    <path
      d="M5.75 10.75 V18 H18.25 V10.75"
      stroke="currentColor"
      stroke-width="1.5"
      stroke-linecap="square"
      stroke-linejoin="miter"
    />
  </svg>
</template>

<style scoped>
.hanko-seal {
  display: block;
  flex-shrink: 0;
  color: var(--accent-primary-text);
}
</style>
