import { describe, expect, it } from 'vitest'
import type { Run } from './schema'
import { criticalCount, metricSummaries, systemDescription } from './service'

function createRun(): Run {
  return {
    id: 12,
    started_at: '2025-01-02T03:04:05Z',
    machine: 'WORKSTATION',
    overall: 'warning',
    results: [
      {
        name: 'Memory',
        status: 'warning',
        summary: 'Memory is in use',
        data: { percent: 42.5, total_gb: 16 },
      },
      {
        name: 'CPU load',
        status: 'ok',
        summary: 'CPU is quiet',
        data: { percent: 12.5, sample_seconds: 1 },
      },
      {
        name: 'Uptime',
        status: 'ok',
        summary: 'Running for 4.5 days',
        data: { days: 4.5 },
      },
      {
        name: 'Disk space',
        status: 'critical',
        summary: 'A disk is almost full',
        data: {
          disks: [
            { device: 'C:', used_percent: 67, status: 'ok' },
            { device: 'D:', used_percent: 92, status: 'critical' },
            { device: 'E:', used_percent: Number.POSITIVE_INFINITY, status: 'critical' },
            null,
          ],
        },
      },
      {
        name: 'System information',
        status: 'info',
        summary: 'System details available',
        data: { os: 'Windows', os_release: '11' },
      },
    ],
  }
}

describe('diagnostic presentation helpers', () => {
  it('summarizes the latest readings and identifies the fullest valid disk', () => {
    const metrics = metricSummaries(createRun())

    expect(metrics.map(({ value }) => value)).toEqual(['42.5%', '12.5%', '92.0%', '4.5 days'])
    expect(metrics[2]).toMatchObject({
      detail: 'D: · fullest',
      status: 'critical',
      fill: 92,
    })
    expect(systemDescription(createRun())).toBe('Windows 11')
  })

  it('returns clear placeholders when there is no run or no usable disk data', () => {
    const metrics = metricSummaries(null)
    const run = createRun()
    run.results.find((result) => result.name === 'Disk space')!.data.disks = [
      { device: 'C:', used_percent: Number.NaN, status: 'ok' },
    ]

    expect(metrics.every(({ value }) => value === '—')).toBe(true)
    expect(metricSummaries(run)[2]).toMatchObject({
      value: '—',
      detail: 'A disk is almost full',
      status: 'critical',
    })
  })

  it('counts only critical and failed checks as critical findings', () => {
    expect(criticalCount(createRun())).toBe(1)
    expect(criticalCount(null)).toBe(0)
  })
})
