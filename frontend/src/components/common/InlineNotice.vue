<script setup lang="ts">
import IconSymbol from '../icons/IconSymbol.vue'

withDefaults(defineProps<{ tone?: 'error' | 'warning' | 'info'; title?: string; message: string }>(), {
  tone: 'error',
})
</script>

<template>
  <div class="inline-notice" :class="`inline-notice--${tone}`" role="alert">
    <IconSymbol :name="tone === 'warning' ? 'warning' : 'info'" :size="18" />
    <div>
      <strong v-if="title">{{ title }}</strong>
      <p>{{ message }}</p>
    </div>
  </div>
</template>
