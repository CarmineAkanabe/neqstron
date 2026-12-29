import { defineStore } from 'pinia'
import { apiErrorMessage } from '../../shared/api/client'
import type { MetricPoint, Run, RunSummary } from '../diagnostics/schema'
import { fetchMetricKeys, fetchMetricSeries, fetchRun, fetchRuns } from './api'

export const useHistoryStore = defineStore('history', {
  state: () => ({
    runs: [] as RunSummary[],
    metrics: [] as string[],
    series: [] as MetricPoint[],
    selectedRun: null as Run | null,
    loading: false,
    error: '' as string,
  }),
  actions: {
    async loadOverview() {
      this.loading = true
      this.error = ''
      try {
        const [runs, metrics] = await Promise.all([fetchRuns(), fetchMetricKeys()])
        this.runs = runs
        this.metrics = metrics
      } catch (error: unknown) {
        this.error = apiErrorMessage(error)
      } finally {
        this.loading = false
      }
    },
    async loadRuns() {
      try {
        this.runs = await fetchRuns()
        this.error = ''
      } catch (error: unknown) {
        this.error = apiErrorMessage(error)
      }
    },
    async loadMetricSeries(key: string) {
      try {
        this.series = await fetchMetricSeries(key)
        this.error = ''
      } catch (error: unknown) {
        this.series = []
        this.error = apiErrorMessage(error)
      }
    },
    async loadRun(id: number) {
      this.loading = true
      this.error = ''
      this.selectedRun = null
      try {
        this.selectedRun = await fetchRun(id)
      } catch (error: unknown) {
        this.error = apiErrorMessage(error)
      } finally {
        this.loading = false
      }
    },
    clearSelectedRun() {
      this.selectedRun = null
      this.error = ''
    },
  },
})
