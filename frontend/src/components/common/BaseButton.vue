<script setup lang="ts">
import IconSymbol, { type IconName } from '../icons/IconSymbol.vue'

withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'quiet'
    size?: 'regular' | 'small'
    type?: 'button' | 'submit'
    icon?: IconName
    disabled?: boolean
    busy?: boolean
  }>(),
  {
    variant: 'primary',
    size: 'regular',
    type: 'button',
    disabled: false,
    busy: false,
  },
)
</script>

<template>
  <button
    :type="type"
    class="button"
    :class="[`button--${variant}`, `button--${size}`]"
    :disabled="disabled || busy"
    :aria-busy="busy"
  >
    <span v-if="busy" class="button__spinner" aria-hidden="true"></span>
    <IconSymbol v-else-if="icon" :name="icon" :size="17" />
    <slot />
  </button>
</template>
