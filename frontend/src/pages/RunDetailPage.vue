<script setup lang="ts">
import { computed, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import EmptyState from '../components/common/EmptyState.vue'
import InlineNotice from '../components/common/InlineNotice.vue'
import PageHeading from '../components/common/PageHeading.vue'
import StatusPill from '../components/common/StatusPill.vue'
import CheckResultCard from '../components/diagnostics/CheckResultCard.vue'
import IconSymbol from '../components/icons/IconSymbol.vue'
import { useHistoryStore } from '../features/history/store'
import { formatDateTime } from '../shared/utils/format'

const route = useRoute()
const history = useHistoryStore()
const runId = computed(() => Number(route.params.id))

watch(
  runId,
  (id) => {
    history.clearSelectedRun()
    if (Number.isSafeInteger(id) && id > 0) void history.loadRun(id)
    else history.error = 'That run identifier is not valid.'
  },
  { immediate: true },
)
</script>

<template>
  <div class="page-stack">
    <div class="back-link-row">
      <RouterLink to="/history" class="back-link"><IconSymbol name="arrow-left" :size="16" /> Back to history</RouterLink>
    </div>

    <InlineNotice v-if="history.error" :message="history.error" title="Run details unavailable" />
    <div v-else-if="history.loading" class="loading-panel" role="status">
      <span class="button__spinner"></span>
      Loading saved run
    </div>

    <template v-else-if="history.selectedRun">
      <PageHeading
        eyebrow="LOCAL ARCHIVE / RUN DETAIL"
        :title="`Diagnostic run #${String(history.selectedRun.id).padStart(3, '0')}`"
        :description="`${history.selectedRun.machine} · ${formatDateTime(history.selectedRun.started_at)}`"
      >
        <template #actions>
          <StatusPill :status="history.selectedRun.overall" />
        </template>
      </PageHeading>

      <section class="run-summary-strip">
        <div>
          <span class="run-summary-strip__label">Completed checks</span>
          <strong>{{ history.selectedRun.results.length }}</strong>
        </div>
        <div>
          <span class="run-summary-strip__label">Needs attention</span>
          <strong>{{ history.selectedRun.results.filter((result) => ['warning', 'critical', 'error'].includes(result.status)).length }}</strong>
        </div>
        <div>
          <span class="run-summary-strip__label">Saved locally</span>
          <strong>{{ formatDateTime(history.selectedRun.started_at) }}</strong>
        </div>
      </section>

      <section class="detail-results">
        <div class="section-heading">
          <div>
            <p class="eyebrow">FINDINGS</p>
            <h2>Check-by-check detail</h2>
          </div>
          <span class="section-heading__meta">Select a row to inspect evidence</span>
        </div>
        <div class="check-list">
          <CheckResultCard
            v-for="result in history.selectedRun.results"
            :key="result.name"
            :result="result"
          />
        </div>
      </section>
    </template>
    <EmptyState
      v-else-if="!history.loading"
      icon="search"
      title="Run not found"
      description="This run may have aged out of local history or its link may be incorrect."
    >
      <template #actions>
        <RouterLink to="/history" class="button button--secondary">Return to history</RouterLink>
      </template>
    </EmptyState>
  </div>
</template>
