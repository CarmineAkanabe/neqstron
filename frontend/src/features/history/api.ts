import {
  MetricListSchema,
  MetricSeriesSchema,
  RunListSchema,
  RunSchema,
  type MetricPoint,
  type Run,
  type RunSummary,
} from '../diagnostics/schema'
import { http } from '../../shared/api/client'

export async function fetchRuns(limit = 100): Promise<RunSummary[]> {
  return RunListSchema.parse((await http.get('/runs', { params: { limit } })).data).runs
}

export async function fetchRun(id: number): Promise<Run> {
  return RunSchema.parse((await http.get(`/runs/${id}`)).data)
}

export async function fetchMetricKeys(): Promise<string[]> {
  return MetricListSchema.parse((await http.get('/metrics')).data).metrics
}

export async function fetchMetricSeries(key: string, limit = 200): Promise<MetricPoint[]> {
  return MetricSeriesSchema.parse(
    (await http.get(`/metrics/${encodeURIComponent(key)}`, { params: { limit } })).data,
  ).series
}
