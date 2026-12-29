import { StatusSchema, type CheckResult, type Run, type Status } from './schema'

export type MetricSummary = {
  label: string
  value: string
  detail: string
  status: Status
  fill: number
  icon: 'memory' | 'cpu' | 'disk' | 'clock'
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function numberField(data: Record<string, unknown>, key: string): number | undefined {
  const value = data[key]
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined
}

function findCheck(run: Run | null, name: string): CheckResult | undefined {
  return run?.results.find((result) => result.name === name)
}

function readPercent(check: CheckResult | undefined): number | undefined {
  if (!check) return undefined
  return numberField(check.data, 'percent')
}

export function metricSummaries(run: Run | null): MetricSummary[] {
  const memory = findCheck(run, 'Memory')
  const cpu = findCheck(run, 'CPU load')
  const uptime = findCheck(run, 'Uptime')
  const disk = findCheck(run, 'Disk space')
  const memoryPercent = readPercent(memory)
  const cpuPercent = readPercent(cpu)
  const days = uptime ? numberField(uptime.data, 'days') : undefined
  const disks = disk && Array.isArray(disk.data.disks) ? disk.data.disks : []
  const fullest = disks
    .filter(isRecord)
    .filter(
      (entry) => typeof entry.used_percent === 'number' && Number.isFinite(entry.used_percent),
    )
    .sort((left, right) => Number(right.used_percent) - Number(left.used_percent))[0]
  const diskPercent =
    fullest && typeof fullest.used_percent === 'number' ? fullest.used_percent : undefined
  const diskName = fullest && typeof fullest.device === 'string' ? fullest.device : 'No disk data'
  const parsedDiskStatus = StatusSchema.safeParse(fullest?.status)

  return [
    {
      label: 'Memory in use',
      value: memoryPercent === undefined ? '—' : `${memoryPercent.toFixed(1)}%`,
      detail:
        memory && typeof memory.data.total_gb === 'number'
          ? `${memory.data.total_gb.toFixed(1)} GB total`
          : memory?.summary ?? 'No reading in this run',
      status: memory?.status ?? 'info',
      fill: memoryPercent ?? 0,
      icon: 'memory',
    },
    {
      label: 'CPU load',
      value: cpuPercent === undefined ? '—' : `${cpuPercent.toFixed(1)}%`,
      detail: cpu ? `Sampled for ${cpu.data.sample_seconds ?? 1}s` : 'No reading in this run',
      status: cpu?.status ?? 'info',
      fill: cpuPercent ?? 0,
      icon: 'cpu',
    },
    {
      label: 'Disk used',
      value: diskPercent === undefined ? '—' : `${diskPercent.toFixed(1)}%`,
      detail: diskPercent === undefined ? disk?.summary ?? 'No reading in this run' : `${diskName} · fullest`,
      status: parsedDiskStatus.success ? parsedDiskStatus.data : disk?.status ?? 'info',
      fill: diskPercent ?? 0,
      icon: 'disk',
    },
    {
      label: 'Uptime',
      value: days === undefined ? '—' : `${days.toFixed(1)} days`,
      detail: uptime?.summary ?? 'No reading in this run',
      status: uptime?.status ?? 'info',
      fill: 0,
      icon: 'clock',
    },
  ]
}

export function systemDescription(run: Run | null): string {
  const system = findCheck(run, 'System information')
  if (!system) return run ? run.machine : 'Awaiting first diagnostic run'
  const os = system.data.os
  const release = system.data.os_release
  if (typeof os === 'string' && typeof release === 'string') return `${os} ${release}`
  return system.summary
}

export function criticalCount(run: Run | null): number {
  return run?.results.filter((result) => result.status === 'critical' || result.status === 'error').length ?? 0
}
