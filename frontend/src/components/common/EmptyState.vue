<script setup lang="ts">
import IconSymbol, { type IconName } from '../icons/IconSymbol.vue'

withDefaults(defineProps<{ icon?: IconName; title: string; description: string }>(), {
  icon: 'activity',
})
</script>

<template>
  <div class="empty-state">
    <span class="empty-state__symbol">
      <IconSymbol :name="icon" :size="22" />
    </span>
    <h2>{{ title }}</h2>
    <p>{{ description }}</p>
    <div v-if="$slots.actions" class="empty-state__actions">
      <slot name="actions" />
    </div>
  </div>
</template>
