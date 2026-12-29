import { defineStore } from 'pinia'
import { apiErrorMessage } from '../../shared/api/client'
import { checkApiHealth, fetchCheckGroups, runDiagnostics } from './api'
import type { CheckGroup, Run } from './schema'

export const useDiagnosticsStore = defineStore('diagnostics', {
  state: () => ({
    apiConnected: false,
    apiChecking: false,
    groups: [] as CheckGroup[],
    activeRun: null as Run | null,
    running: false,
    error: '' as string,
  }),
  actions: {
    async checkConnection() {
      this.apiChecking = true
      try {
        await checkApiHealth()
        this.apiConnected = true
        this.error = ''
        if (this.groups.length === 0) this.groups = await fetchCheckGroups()
      } catch (error: unknown) {
        this.apiConnected = false
        this.error = apiErrorMessage(error)
      } finally {
        this.apiChecking = false
      }
    },
    async run(group?: CheckGroup) {
      if (this.running) return null
      this.running = true
      this.error = ''
      try {
        this.activeRun = await runDiagnostics(group)
        this.apiConnected = true
        return this.activeRun
      } catch (error: unknown) {
        this.apiConnected = false
        this.error = apiErrorMessage(error)
        return null
      } finally {
        this.running = false
      }
    },
  },
})
