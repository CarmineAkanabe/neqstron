<script setup lang="ts">
import { computed, ref } from 'vue'
import type { CheckResult } from '../../features/diagnostics/schema'
import IconSymbol, { type IconName } from '../icons/IconSymbol.vue'
import StatusPill from '../common/StatusPill.vue'
import ResultEvidence from './ResultEvidence.vue'

const props = defineProps<{ result: CheckResult }>()
const expanded = ref(false)

const panelId = computed(() =>
  `result-${props.result.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`,
)

const icon = computed<IconName>(() => {
  const name = props.result.name.toLowerCase()
  if (name.includes('memory')) return 'memory'
  if (name.includes('cpu')) return 'cpu'
  if (name.includes('disk')) return 'disk'
  if (name.includes('uptime')) return 'clock'
  if (name.includes('network') || name.includes('internet') || name.includes('dns') || name.includes('gateway')) {
    return 'network'
  }
  if (name.includes('service')) return 'service'
  if (name.includes('event')) return 'event'
  if (name.includes('system')) return 'monitor'
  return 'activity'
})
</script>

<template>
  <article class="check-card" :class="`check-card--${result.status}`">
    <button
      class="check-card__trigger"
      type="button"
      :aria-expanded="expanded"
      :aria-controls="panelId"
      @click="expanded = !expanded"
    >
      <span class="check-card__icon"><IconSymbol :name="icon" :size="18" /></span>
      <span class="check-card__copy">
        <span class="check-card__name">{{ result.name }}</span>
        <span class="check-card__summary">{{ result.summary }}</span>
      </span>
      <StatusPill :status="result.status" />
      <IconSymbol class="check-card__chevron" :class="{ 'is-expanded': expanded }" name="chevron" :size="16" />
    </button>
    <div v-if="expanded" :id="panelId" class="check-card__details">
      <p v-if="result.suggestion" class="check-card__suggestion">
        <IconSymbol name="info" :size="16" />
        <span>{{ result.suggestion }}</span>
      </p>
      <ResultEvidence :result="result" />
    </div>
  </article>
</template>
