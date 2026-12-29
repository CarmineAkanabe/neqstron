<script setup lang="ts">
import { computed } from 'vue'
import type { MetricSummary } from '../../features/diagnostics/service'
import IconSymbol from '../icons/IconSymbol.vue'
import StatusPill from './StatusPill.vue'

const props = defineProps<MetricSummary>()
const normalizedFill = computed(() => Math.min(100, Math.max(0, props.fill)))
const width = computed(() => `${normalizedFill.value}%`)
</script>

<template>
  <article class="metric-card">
    <div class="metric-card__top">
      <span class="metric-card__icon"><IconSymbol :name="icon" :size="18" /></span>
      <span class="metric-card__label">{{ label }}</span>
      <StatusPill :status="status" />
    </div>
    <div class="metric-card__value">{{ value }}</div>
    <p class="metric-card__detail">{{ detail }}</p>
    <div
      v-if="icon !== 'clock' && value !== '—'"
      class="metric-card__track"
      role="progressbar"
      :aria-label="label"
      :aria-valuenow="normalizedFill"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <span :style="{ width }"></span>
    </div>
    <div v-else class="metric-card__rule"></div>
  </article>
</template>
