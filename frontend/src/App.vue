<script setup lang="ts">
import { watch } from 'vue'
import { RouterView } from 'vue-router'
import { useUiStore } from './shared/stores/ui'

const ui = useUiStore()

watch(
  () => ui.theme,
  (theme) => {
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme
  },
  { immediate: true },
)
</script>

<template>
  <RouterView />
</template>
