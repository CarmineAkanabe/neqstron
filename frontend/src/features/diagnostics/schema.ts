import { z } from 'zod'

export const StatusSchema = z.enum(['info', 'ok', 'warning', 'critical', 'error'])
export const CheckGroupSchema = z.enum(['system', 'network', 'health', 'services', 'events'])

export const CheckResultSchema = z.object({
  name: z.string(),
  status: StatusSchema,
  summary: z.string(),
  suggestion: z.string().nullable().optional(),
  data: z.record(z.string(), z.unknown()).default({}),
})

export const RunSchema = z.object({
  id: z.number().int().positive(),
  started_at: z.string(),
  machine: z.string(),
  overall: StatusSchema,
  results: z.array(CheckResultSchema),
})

export const RunSummarySchema = RunSchema.pick({
  id: true,
  started_at: true,
  machine: true,
  overall: true,
})

export const RunListSchema = z.object({ runs: z.array(RunSummarySchema) })
export const GroupListSchema = z.object({ groups: z.array(CheckGroupSchema) })
export const HealthSchema = z.object({ status: z.literal('ok') })
export const MetricListSchema = z.object({ metrics: z.array(z.string()) })
export const MetricSeriesSchema = z.object({
  key: z.string(),
  series: z.array(z.object({ t: z.string(), value: z.number() })),
})

export type CheckGroup = z.infer<typeof CheckGroupSchema>
export type CheckResult = z.infer<typeof CheckResultSchema>
export type Run = z.infer<typeof RunSchema>
export type RunSummary = z.infer<typeof RunSummarySchema>
export type MetricPoint = z.infer<typeof MetricSeriesSchema>['series'][number]
export type Status = z.infer<typeof StatusSchema>
