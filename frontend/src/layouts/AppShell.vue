<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { useDiagnosticsStore } from '../features/diagnostics/store'
import { useUiStore } from '../shared/stores/ui'
import IconSymbol from '../components/icons/IconSymbol.vue'

const route = useRoute()
const ui = useUiStore()
const diagnostics = useDiagnosticsStore()
const pageTitle = computed(() => String(route.meta.title ?? 'Workspace'))

const links = [
  { to: '/', label: 'Overview', icon: 'overview' as const },
  { to: '/history', label: 'History & trends', icon: 'history' as const },
]

onMounted(() => diagnostics.checkConnection())
</script>

<template>
  <div class="app-shell">
    <button
      v-if="ui.mobileNavigationOpen"
      class="sidebar-scrim"
      type="button"
      aria-label="Close navigation"
      @click="ui.closeMobileNavigation()"
    ></button>
    <aside class="sidebar" :class="{ 'sidebar--open': ui.mobileNavigationOpen }">
      <RouterLink class="brand" to="/" aria-label="Neqstron overview" @click="ui.closeMobileNavigation()">
        <span class="brand__mark" aria-hidden="true">
          <svg viewBox="0 0 34 34" fill="none">
            <path d="M7 25V9l9.8 12V9M20.5 25V9L27 17" />
            <circle cx="27" cy="24" r="2" />
          </svg>
        </span>
        <span class="brand__wordmark">
          <strong>NEQSTRON</strong>
          <small>SYSTEM DIAGNOSTICS</small>
        </span>
      </RouterLink>
      <button
        class="sidebar__close icon-button"
        type="button"
        aria-label="Close navigation"
        @click="ui.closeMobileNavigation()"
      >
        <IconSymbol name="close" :size="19" />
      </button>

      <div class="sidebar__section-label">Workspace</div>
      <nav class="primary-nav" aria-label="Primary navigation">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="primary-nav__link"
          active-class="primary-nav__link--active"
          @click="ui.closeMobileNavigation()"
        >
          <IconSymbol :name="link.icon" :size="18" />
          <span>{{ link.label }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar__spacer"></div>
      <div class="sidebar-note">
        <span class="sidebar-note__glyph"><IconSymbol name="shield" :size="17" /></span>
        <div>
          <strong>Local by design</strong>
          <span>Read-only system checks</span>
        </div>
      </div>
      <div class="sidebar__version">NEQSTRON <span>·</span> DESKTOP</div>
    </aside>

    <div class="app-shell__main">
      <header class="topbar">
        <div class="topbar__leading">
          <button
            class="icon-button mobile-menu"
            type="button"
            :aria-label="ui.mobileNavigationOpen ? 'Close navigation' : 'Open navigation'"
            :aria-expanded="ui.mobileNavigationOpen"
            @click="ui.mobileNavigationOpen = !ui.mobileNavigationOpen"
          >
            <IconSymbol :name="ui.mobileNavigationOpen ? 'close' : 'menu'" :size="20" />
          </button>
          <div class="topbar__location">
            <span>Neqstron</span>
            <IconSymbol name="chevron" :size="14" />
            <strong>{{ pageTitle }}</strong>
          </div>
        </div>
        <div class="topbar__tools">
          <button
            v-if="!diagnostics.apiConnected"
            class="engine-status engine-status--offline"
            type="button"
            :disabled="diagnostics.apiChecking"
            @click="diagnostics.checkConnection()"
          >
            <span class="engine-status__dot"></span>
            <span>{{ diagnostics.apiChecking ? 'Connecting' : 'Reconnect local engine' }}</span>
            <IconSymbol name="refresh" :size="15" />
          </button>
          <span v-else class="engine-status">
            <span class="engine-status__dot"></span>
            <span>Local engine online</span>
          </span>
          <span class="topbar__divider"></span>
          <button
            class="icon-button theme-toggle"
            type="button"
            :aria-label="ui.theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme'"
            :title="ui.theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme'"
            @click="ui.toggleTheme()"
          >
            <IconSymbol :name="ui.theme === 'light' ? 'moon' : 'sun'" :size="18" />
          </button>
        </div>
      </header>

      <main class="workspace">
        <RouterView v-slot="{ Component }">
          <Transition name="page" mode="out-in">
            <component :is="Component" />
          </Transition>
        </RouterView>
      </main>
    </div>
  </div>
</template>
