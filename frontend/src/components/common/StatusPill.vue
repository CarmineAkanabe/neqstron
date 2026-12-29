<script setup lang="ts">
import type { Status } from '../../features/diagnostics/schema'

defineProps<{ status: Status }>()

const labels: Record<Status, string> = {
  info: 'Info',
  ok: 'Healthy',
  warning: 'Warning',
  critical: 'Critical',
  error: 'Error',
}
</script>

<template>
  <span class="status-pill" :class="`status-pill--${status}`">
    <span class="status-pill__marker" aria-hidden="true"></span>
    {{ labels[status] }}
  </span>
</template>
