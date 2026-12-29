<script setup lang="ts">
import { RouterLink } from 'vue-router'
import EmptyState from '../components/common/EmptyState.vue'
import IconSymbol from '../components/icons/IconSymbol.vue'
</script>

<template>
  <section class="not-found-page">
    <span class="not-found-page__code">404</span>
    <EmptyState
      icon="search"
      title="That page isn't here"
      description="The address may have changed, or the page may not exist."
    >
      <template #actions>
        <RouterLink to="/" class="button button--primary">
          Return to overview <IconSymbol name="arrow-right" :size="16" />
        </RouterLink>
      </template>
    </EmptyState>
  </section>
</template>
