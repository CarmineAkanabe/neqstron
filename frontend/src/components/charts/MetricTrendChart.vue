<script setup lang="ts">
import { computed } from 'vue'
import type { MetricPoint } from '../../features/diagnostics/schema'

const props = defineProps<{
  points: MetricPoint[]
  label: string
  unit: string
}>()

const width = 720
const height = 250
const left = 52
const right = 18
const top = 18
const bottom = 38

const chart = computed(() => {
  const values = props.points.map((point) => point.value)
  const rawMax = Math.max(0, ...values)
  const max = rawMax === 0 ? 1 : rawMax * 1.12
  const plotWidth = width - left - right
  const plotHeight = height - top - bottom
  const coords = props.points.map((point, index) => {
    const x = props.points.length === 1 ? left + plotWidth / 2 : left + (plotWidth * index) / (props.points.length - 1)
    const y = top + plotHeight - (point.value / max) * plotHeight
    return { x, y, point }
  })
  const line = coords.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`).join(' ')
  const area = coords.length
    ? `${line} L ${coords[coords.length - 1]!.x} ${height - bottom} L ${coords[0]!.x} ${height - bottom} Z`
    : ''
  const ticks = Array.from({ length: 4 }, (_, index) => {
    const value = (max * (3 - index)) / 3
    return { value, y: top + (plotHeight * index) / 3 }
  })
  const labels =
    coords.length <= 1
      ? coords
      : [coords[0]!, coords[Math.floor((coords.length - 1) / 2)]!, coords[coords.length - 1]!]
  return { coords, line, area, ticks, labels, max }
})

function formatValue(value: number): string {
  return `${Number.isInteger(value) ? value : value.toFixed(1)}${props.unit}`
}

function formatTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(date)
}
</script>

<template>
  <div v-if="points.length" class="trend-chart">
    <div class="trend-chart__summary">
      <span>{{ points.length }} recorded readings</span>
      <span>Peak {{ formatValue(chart.max / 1.12) }}</span>
    </div>
    <svg
      class="trend-chart__svg"
      :viewBox="`0 0 ${width} ${height}`"
      role="img"
      :aria-label="`${label} trend across ${points.length} saved readings`"
    >
      <defs>
        <linearGradient id="trend-fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" class="trend-chart__gradient-start" />
          <stop offset="100%" class="trend-chart__gradient-end" />
        </linearGradient>
      </defs>
      <g v-for="tick in chart.ticks" :key="tick.y">
        <line :x1="left" :x2="width - right" :y1="tick.y" :y2="tick.y" class="trend-chart__gridline" />
        <text :x="left - 10" :y="tick.y + 4" text-anchor="end" class="trend-chart__axis-label">
          {{ formatValue(tick.value) }}
        </text>
      </g>
      <path :d="chart.area" fill="url(#trend-fill)" />
      <path :d="chart.line" class="trend-chart__line" />
      <g v-for="point in chart.coords" :key="point.point.t">
        <circle :cx="point.x" :cy="point.y" r="4" class="trend-chart__point">
          <title>{{ formatTime(point.point.t) }} · {{ formatValue(point.point.value) }}</title>
        </circle>
      </g>
      <text
        v-for="(point, index) in chart.labels"
        :key="`${point.point.t}-${index}`"
        :x="point.x"
        :y="height - 10"
        :text-anchor="index === 0 ? 'start' : index === chart.labels.length - 1 ? 'end' : 'middle'"
        class="trend-chart__axis-label"
      >
        {{ formatTime(point.point.t) }}
      </text>
    </svg>
  </div>
  <div v-else class="chart-empty">
    <span class="chart-empty__line"></span>
    <p>Not enough history for this chart yet.</p>
    <small>Run diagnostics again to add another reading.</small>
  </div>
</template>
