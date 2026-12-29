<script setup lang="ts">
import { computed } from 'vue'
import type { CheckResult } from '../../features/diagnostics/schema'

const props = defineProps<{ result: CheckResult }>()

type EvidenceTable = {
  key: string
  title: string
  columns: string[]
  rows: Record<string, unknown>[]
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function titleCase(value: string): string {
  return value
    .replace(/_/g, ' ')
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function display(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (Array.isArray(value)) return value.map(display).join(', ')
  if (isRecord(value)) return Object.entries(value).map(([key, item]) => `${titleCase(key)}: ${display(item)}`).join(' · ')
  return String(value)
}

const scalarFacts = computed(() =>
  Object.entries(props.result.data).filter(
    ([, value]) => value === null || ['string', 'number', 'boolean'].includes(typeof value),
  ),
)

const tables = computed<EvidenceTable[]>(() =>
  Object.entries(props.result.data).flatMap(([key, value]) => {
    if (!Array.isArray(value)) return []
    const rows = value.filter(isRecord)
    if (rows.length === 0) return []
    const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))]
    return [{ key, title: titleCase(key), columns, rows }]
  }),
)
</script>

<template>
  <div v-if="scalarFacts.length || tables.length" class="evidence">
    <dl v-if="scalarFacts.length" class="evidence__facts">
      <div v-for="[key, value] in scalarFacts" :key="key" class="evidence__fact">
        <dt>{{ titleCase(key) }}</dt>
        <dd>{{ display(value) }}</dd>
      </div>
    </dl>
    <section v-for="table in tables" :key="table.key" class="evidence__table-wrap">
      <h4>{{ table.title }}</h4>
      <div class="evidence__table-scroll">
        <table class="evidence__table">
          <thead>
            <tr>
              <th v-for="column in table.columns" :key="column">{{ titleCase(column) }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, index) in table.rows" :key="index">
              <td v-for="column in table.columns" :key="column">{{ display(row[column]) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
  <p v-else class="evidence__empty">No additional structured detail was returned for this check.</p>
</template>
