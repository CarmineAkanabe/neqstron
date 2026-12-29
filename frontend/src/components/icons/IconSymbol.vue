<script setup lang="ts">
export type IconName =
  | 'overview'
  | 'history'
  | 'sun'
  | 'moon'
  | 'menu'
  | 'close'
  | 'activity'
  | 'memory'
  | 'cpu'
  | 'disk'
  | 'clock'
  | 'network'
  | 'service'
  | 'event'
  | 'chevron'
  | 'arrow-right'
  | 'arrow-left'
  | 'play'
  | 'refresh'
  | 'check'
  | 'warning'
  | 'info'
  | 'search'
  | 'calendar'
  | 'external'
  | 'monitor'
  | 'shield'

withDefaults(defineProps<{ name: IconName; size?: number }>(), { size: 18 })
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <template v-if="name === 'overview'">
      <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
      <path d="M17 13.5v7M13.5 17h7" />
    </template>
    <template v-else-if="name === 'history'">
      <path d="M4.2 8.3A8.3 8.3 0 1 1 3.8 13" />
      <path d="M4 4.5v4h4M12 7.5v5l3.2 1.8" />
    </template>
    <template v-else-if="name === 'sun'">
      <circle cx="12" cy="12" r="3.7" />
      <path d="M12 2.5v2M12 19.5v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2.5 12h2m15 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </template>
    <template v-else-if="name === 'moon'">
      <path d="M19.2 15.1A8 8 0 0 1 8.9 4.8 8.2 8.2 0 1 0 19.2 15.1Z" />
      <path d="m16.7 4.1.5 1.4 1.4.5-1.4.5-.5 1.4-.5-1.4-1.4-.5 1.4-.5.5-1.4Z" />
    </template>
    <template v-else-if="name === 'menu'">
      <path d="M4 6.5h16M4 12h16M4 17.5h16" />
    </template>
    <template v-else-if="name === 'close'">
      <path d="m6 6 12 12M18 6 6 18" />
    </template>
    <template v-else-if="name === 'activity'">
      <path d="M3 12h4l2.2-6 4.1 12 2.2-6H21" />
    </template>
    <template v-else-if="name === 'memory'">
      <rect x="5" y="5" width="14" height="14" rx="2" />
      <path d="M9 2.5v2.5m6-2.5v2.5M9 19v2.5m6-2.5v2.5M2.5 9H5m-2.5 6H5M19 9h2.5M19 15h2.5M9 9h6v6H9z" />
    </template>
    <template v-else-if="name === 'cpu'">
      <rect x="6" y="6" width="12" height="12" rx="2" />
      <path d="M9 9h6v6H9zM9 2.5V6m6-3.5V6M9 18v3.5m6-3.5v3.5M2.5 9H6m-3.5 6H6M18 9h3.5M18 15h3.5" />
    </template>
    <template v-else-if="name === 'disk'">
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <path d="M8 4v5h8V4m-8 12h.01M12 16h.01M16 16h.01" />
    </template>
    <template v-else-if="name === 'clock'">
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 7v5l3.5 2" />
    </template>
    <template v-else-if="name === 'network'">
      <circle cx="5" cy="12" r="2" />
      <circle cx="19" cy="6" r="2" />
      <circle cx="19" cy="18" r="2" />
      <path d="m7 11 10-4m-10 6 10 4" />
    </template>
    <template v-else-if="name === 'service'">
      <path d="M12 3.5 14 5l2.5-.2.7 2.4 2.1 1.4-.8 2.4.8 2.4-2.1 1.4-.7 2.4L14 17l-2 1.5L10 17l-2.5.2-.7-2.4-2.1-1.4.8-2.4-.8-2.4 2.1-1.4.7-2.4L10 5l2-1.5Z" />
      <circle cx="12" cy="11.5" r="2.7" />
    </template>
    <template v-else-if="name === 'event'">
      <path d="M5 4h14v16H5zM8 8h8M8 12h5M8 16h3" />
      <path d="M16.5 14.5v2m0 1.5h.01" />
    </template>
    <template v-else-if="name === 'chevron'">
      <path d="m9 5 7 7-7 7" />
    </template>
    <template v-else-if="name === 'arrow-right'">
      <path d="M4 12h15m-6-6 6 6-6 6" />
    </template>
    <template v-else-if="name === 'arrow-left'">
      <path d="M20 12H5m6 6-6-6 6-6" />
    </template>
    <template v-else-if="name === 'play'">
      <path d="m8 5 11 7-11 7V5Z" fill="currentColor" stroke="none" />
    </template>
    <template v-else-if="name === 'refresh'">
      <path d="M20 7v5h-5M4 17v-5h5" />
      <path d="M5.5 9a7 7 0 0 1 11.8-2L20 12M4 12l2.7 5a7 7 0 0 0 11.8-2" />
    </template>
    <template v-else-if="name === 'check'">
      <path d="m5 12 4.5 4.5L19 7" />
    </template>
    <template v-else-if="name === 'warning'">
      <path d="M12 3 2.8 19h18.4L12 3Z" />
      <path d="M12 9v4m0 3h.01" />
    </template>
    <template v-else-if="name === 'info'">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5m0-8h.01" />
    </template>
    <template v-else-if="name === 'search'">
      <circle cx="10.8" cy="10.8" r="6.8" />
      <path d="m16 16 4.5 4.5" />
    </template>
    <template v-else-if="name === 'calendar'">
      <rect x="3.5" y="5" width="17" height="16" rx="2" />
      <path d="M7.5 3v4m9-4v4M3.5 9.5h17M8 13h.01M12 13h.01M16 13h.01M8 17h.01M12 17h.01" />
    </template>
    <template v-else-if="name === 'external'">
      <path d="M14 4h6v6m-.5-5.5L11 13" />
      <path d="M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5" />
    </template>
    <template v-else-if="name === 'monitor'">
      <rect x="3" y="4" width="18" height="13" rx="2" />
      <path d="M8 21h8m-4-4v4m-5-9h3l1.5-3 2.5 5 1.5-2H19" />
    </template>
    <template v-else-if="name === 'shield'">
      <path d="M12 3 19 6v5c0 4.7-2.9 8-7 10-4.1-2-7-5.3-7-10V6l7-3Z" />
      <path d="m9 12 2 2 4-4" />
    </template>
  </svg>
</template>
