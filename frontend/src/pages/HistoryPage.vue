<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import EmptyState from '../components/common/EmptyState.vue'
import InlineNotice from '../components/common/InlineNotice.vue'
import PageHeading from '../components/common/PageHeading.vue'
import StatusPill from '../components/common/StatusPill.vue'
import MetricTrendChart from '../components/charts/MetricTrendChart.vue'
import IconSymbol from '../components/icons/IconSymbol.vue'
import { useHistoryStore } from '../features/history/store'
import { formatDateTime } from '../shared/utils/format'

const history = useHistoryStore()
const selectedMetric = ref('')

const selectedLabel = computed(() => metricLabel(selectedMetric.value))
const selectedUnit = computed(() => metricUnit(selectedMetric.value))

function metricLabel(key: string): string {
  if (key === 'memory.used_percent') return 'Memory used'
  if (key === 'cpu.percent') return 'CPU load'
  if (key === 'uptime.days') return 'System uptime'
  if (key === 'dns.slowest_ms') return 'Slowest DNS lookup'
  if (key === 'events.errors_24h') return 'Event log errors'
  if (key === 'internet.targets_reachable') return 'Reachable internet targets'
  const disk = /^disk\.(.+)\.used_percent$/.exec(key)
  if (disk) return `${disk[1]} disk used`
  return key.replace(/[._]/g, ' ')
}

function metricUnit(key: string): string {
  if (key.includes('percent')) return '%'
  if (key.endsWith('_ms')) return ' ms'
  if (key === 'uptime.days') return ' days'
  if (key === 'events.errors_24h') return ' errors'
  if (key === 'internet.targets_reachable') return ' targets'
  return ''
}

watch(selectedMetric, (key) => {
  if (key) void history.loadMetricSeries(key)
})

onMounted(async () => {
  await history.loadOverview()
  selectedMetric.value = history.metrics.includes('memory.used_percent')
    ? 'memory.used_percent'
    : (history.metrics[0] ?? '')
})
</script>

<template>
  <div class="page-stack">
    <PageHeading
      eyebrow="LOCAL ARCHIVE / TRENDS"
      title="Patterns, not just snapshots."
      description="Review past checks and see how this machine has changed over time."
    >
      <template #actions>
        <span class="archive-count">
          <IconSymbol name="history" :size="16" />
          {{ history.runs.length }} saved {{ history.runs.length === 1 ? 'run' : 'runs' }}
        </span>
      </template>
    </PageHeading>

    <InlineNotice v-if="history.error" :message="history.error" title="History could not be loaded" />

    <template v-if="history.runs.length">
      <section class="trend-panel">
        <div class="trend-panel__head">
          <div>
            <p class="eyebrow">MEASURE OVER TIME</p>
            <h2>{{ selectedLabel }}</h2>
            <p class="panel-description">The newest readings, shown oldest to newest.</p>
          </div>
          <div class="trend-panel__controls">
            <label class="sr-only" for="metric-select">Choose a metric</label>
            <select id="metric-select" v-model="selectedMetric" class="scope-select">
              <option v-for="key in history.metrics" :key="key" :value="key">{{ metricLabel(key) }}</option>
            </select>
          </div>
        </div>
        <MetricTrendChart :points="history.series" :label="selectedLabel" :unit="selectedUnit" />
      </section>

      <section class="history-panel">
        <div class="section-heading">
          <div>
            <p class="eyebrow">RUN ARCHIVE</p>
            <h2>Recent diagnostic runs</h2>
          </div>
          <span class="section-heading__meta">Newest first · up to 100</span>
        </div>
        <div class="history-table-wrap">
          <table class="history-table">
            <thead>
              <tr>
                <th scope="col">Run</th>
                <th scope="col">Date and time</th>
                <th scope="col">Machine</th>
                <th scope="col">Overall</th>
                <th scope="col"><span class="sr-only">Open run</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="run in history.runs" :key="run.id">
                <td class="history-table__id">#{{ String(run.id).padStart(3, '0') }}</td>
                <td>{{ formatDateTime(run.started_at) }}</td>
                <td class="history-table__machine">{{ run.machine }}</td>
                <td><StatusPill :status="run.overall" /></td>
                <td>
                  <RouterLink
                    class="table-open-link"
                    :to="{ name: 'run-detail', params: { id: run.id } }"
                    :aria-label="`Open run ${run.id}`"
                  >
                    <IconSymbol name="arrow-right" :size="17" />
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>

    <EmptyState
      v-else-if="!history.loading && !history.error"
      icon="history"
      title="Your history starts with a check"
      description="Run a diagnostic from Overview. Neqstron keeps the newest 1,000 runs on this device."
    >
      <template #actions>
        <RouterLink to="/" class="button button--primary">
          Go to overview <IconSymbol name="arrow-right" :size="16" />
        </RouterLink>
      </template>
    </EmptyState>
    <div v-else-if="history.loading" class="loading-panel" role="status">
      <span class="button__spinner"></span>
      Loading local history
    </div>
  </div>
</template>
