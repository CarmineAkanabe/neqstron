<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import BaseButton from '../components/common/BaseButton.vue'
import EmptyState from '../components/common/EmptyState.vue'
import InlineNotice from '../components/common/InlineNotice.vue'
import MetricCard from '../components/common/MetricCard.vue'
import PageHeading from '../components/common/PageHeading.vue'
import StatusPill from '../components/common/StatusPill.vue'
import CheckResultCard from '../components/diagnostics/CheckResultCard.vue'
import IconSymbol from '../components/icons/IconSymbol.vue'
import { metricSummaries, systemDescription } from '../features/diagnostics/service'
import type { CheckGroup } from '../features/diagnostics/schema'
import { useDiagnosticsStore } from '../features/diagnostics/store'
import { useHistoryStore } from '../features/history/store'
import { formatDateTime } from '../shared/utils/format'

type GroupOption = 'all' | CheckGroup

const diagnostics = useDiagnosticsStore()
const history = useHistoryStore()
const selectedGroup = ref<GroupOption>('all')

const options: { value: GroupOption; label: string }[] = [
  { value: 'all', label: 'Full diagnostic' },
  { value: 'system', label: 'System information' },
  { value: 'network', label: 'Network' },
  { value: 'health', label: 'System health' },
  { value: 'services', label: 'Windows services' },
  { value: 'events', label: 'Event log' },
]

const latestRun = computed(() => diagnostics.activeRun)
const metrics = computed(() => metricSummaries(latestRun.value))
const machineDescription = computed(() => systemDescription(latestRun.value))
const attentionCount = computed(
  () => latestRun.value?.results.filter((result) => ['warning', 'critical', 'error'].includes(result.status)).length ?? 0,
)
const assessmentTitle = computed(() => {
  if (!latestRun.value) return 'Ready when you are'
  if (latestRun.value.overall === 'ok') return 'Everything looks steady'
  if (latestRun.value.overall === 'warning') return 'A few items need a closer look'
  if (latestRun.value.overall === 'critical') return 'Action is recommended'
  if (latestRun.value.overall === 'error') return 'Some checks need attention'
  return 'Assessment complete'
})

async function loadLatestRun() {
  await history.loadOverview()
  const latest = history.runs[0]
  if (latest) {
    await history.loadRun(latest.id)
    diagnostics.activeRun = history.selectedRun
  }
}

async function runNow() {
  const group = selectedGroup.value === 'all' ? undefined : selectedGroup.value
  const run = await diagnostics.run(group)
  if (run) await loadLatestRun()
}

onMounted(loadLatestRun)
</script>

<template>
  <div class="page-stack">
    <PageHeading
      eyebrow="LOCAL SYSTEM / OVERVIEW"
      title="A clear read on your system."
      description="Run a focused health check or take a complete snapshot of this machine."
    >
      <template #actions>
        <label class="sr-only" for="diagnostic-scope">Diagnostic scope</label>
        <select id="diagnostic-scope" v-model="selectedGroup" class="scope-select" :disabled="diagnostics.running">
          <option v-for="option in options" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
        <BaseButton :busy="diagnostics.running" icon="play" @click="runNow">
          {{ diagnostics.running ? 'Checking system' : 'Run diagnostic' }}
        </BaseButton>
      </template>
    </PageHeading>

    <InlineNotice
      v-if="diagnostics.error"
      :message="diagnostics.error"
      title="The local diagnostics service is unavailable"
    />
    <InlineNotice
      v-else-if="history.error"
      :message="history.error"
      title="Could not load diagnostic history"
    />

    <section class="assessment-grid" aria-label="Latest system assessment">
      <article
        class="assessment-card"
        :class="latestRun ? `assessment-card--${latestRun.overall}` : 'assessment-card--empty'"
      >
        <div class="assessment-card__topline">
          <span class="eyebrow">LATEST ASSESSMENT</span>
          <StatusPill v-if="latestRun" :status="latestRun.overall" />
          <span v-else class="assessment-card__pending">NO RUN YET</span>
        </div>
        <div class="assessment-card__content">
          <div class="assessment-card__mark" aria-hidden="true">
            <IconSymbol :name="latestRun?.overall === 'ok' ? 'check' : latestRun ? 'warning' : 'activity'" :size="25" />
          </div>
          <div>
            <h2>{{ assessmentTitle }}</h2>
            <p v-if="latestRun">
              {{ attentionCount === 0 ? 'No findings need follow-up.' : `${attentionCount} check${attentionCount === 1 ? '' : 's'} flagged for review.` }}
              Last run {{ formatDateTime(latestRun.started_at) }}.
            </p>
            <p v-else>Run a diagnostic to establish a baseline and see the health of this machine.</p>
          </div>
        </div>
        <div class="assessment-card__footer">
          <span><IconSymbol name="monitor" :size="15" /> {{ machineDescription }}</span>
          <span v-if="latestRun">{{ latestRun.results.length }} checks recorded</span>
          <span v-else>Results stay on this device</span>
        </div>
        <span class="assessment-card__ornament" aria-hidden="true"></span>
      </article>

      <article class="system-card">
        <div class="system-card__heading">
          <span class="system-card__glyph"><IconSymbol name="monitor" :size="18" /></span>
          <span class="eyebrow">THIS MACHINE</span>
        </div>
        <h2>{{ latestRun?.machine ?? 'Local workstation' }}</h2>
        <p>{{ machineDescription }}</p>
        <div class="system-card__footer">
          <span class="system-card__dot"></span>
          <span>{{ diagnostics.apiConnected ? 'Connected to local engine' : 'Waiting for local engine' }}</span>
        </div>
      </article>
    </section>

    <section class="metric-grid" aria-label="Key system readings">
      <MetricCard v-for="metric in metrics" :key="metric.label" v-bind="metric" />
    </section>

    <section class="content-columns">
      <div class="content-column content-column--wide">
        <div class="section-heading">
          <div>
            <p class="eyebrow">RESULTS</p>
            <h2>Latest checks</h2>
          </div>
          <span v-if="latestRun" class="section-heading__meta">{{ latestRun.results.length }} checks</span>
        </div>

        <div v-if="latestRun?.results.length" class="check-list">
          <CheckResultCard
            v-for="result in latestRun.results"
            :key="result.name"
            :result="result"
          />
        </div>
        <EmptyState
          v-else
          icon="activity"
          title="Your first system snapshot is one click away"
          description="Neqstron checks this machine locally and keeps a private history of each run."
        >
          <template #actions>
            <BaseButton :busy="diagnostics.running" icon="play" @click="runNow">
              {{ diagnostics.running ? 'Checking system' : 'Run first diagnostic' }}
            </BaseButton>
          </template>
        </EmptyState>
      </div>

      <aside class="content-column content-column--narrow">
        <div class="section-heading">
          <div>
            <p class="eyebrow">LOCAL ARCHIVE</p>
            <h2>Recent runs</h2>
          </div>
          <RouterLink class="text-link" to="/history">All runs <IconSymbol name="arrow-right" :size="15" /></RouterLink>
        </div>

        <div v-if="history.runs.length" class="recent-runs">
          <RouterLink
            v-for="run in history.runs.slice(0, 5)"
            :key="run.id"
            class="recent-run"
            :to="{ name: 'run-detail', params: { id: run.id } }"
          >
            <span class="recent-run__id">#{{ String(run.id).padStart(3, '0') }}</span>
            <span class="recent-run__main">
              <strong>{{ formatDateTime(run.started_at) }}</strong>
              <small>{{ run.machine }}</small>
            </span>
            <StatusPill :status="run.overall" />
            <IconSymbol name="chevron" :size="15" />
          </RouterLink>
        </div>
        <EmptyState
          v-else
          class="recent-runs-empty"
          icon="history"
          title="No saved runs"
          description="Completed diagnostics will appear here."
        />
        <div class="privacy-note">
          <IconSymbol name="shield" :size="16" />
          <p>Reports and history are stored locally. No account or cloud sync.</p>
        </div>
      </aside>
    </section>
  </div>
</template>
