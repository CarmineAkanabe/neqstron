import {
  CheckResultSchema,
  GroupListSchema,
  HealthSchema,
  RunSchema,
  type CheckGroup,
  type Run,
} from './schema'
import { http } from '../../shared/api/client'

export async function checkApiHealth(): Promise<void> {
  HealthSchema.parse((await http.get('/health')).data)
}

export async function fetchCheckGroups(): Promise<CheckGroup[]> {
  return GroupListSchema.parse((await http.get('/groups')).data).groups
}

export async function runDiagnostics(group?: CheckGroup): Promise<Run> {
  const response = await http.post('/runs', null, {
    params: group ? { group } : undefined,
  })
  return RunSchema.parse(response.data)
}

export function parseCheckResult(data: unknown) {
  return CheckResultSchema.parse(data)
}
