import { defineStore } from 'pinia'

export type ThemeMode = 'light' | 'dark'

function isStorageException(error: unknown): error is DOMException {
  return (
    error instanceof DOMException &&
    (error.name === 'SecurityError' || error.name === 'QuotaExceededError')
  )
}

function initialTheme(): ThemeMode {
  try {
    return localStorage.getItem('neqstron-theme') === 'dark' ? 'dark' : 'light'
  } catch (error: unknown) {
    if (isStorageException(error)) return 'light'
    throw error
  }
}

export const useUiStore = defineStore('ui', {
  state: () => ({
    theme: initialTheme(),
    mobileNavigationOpen: false,
  }),
  actions: {
    toggleTheme() {
      this.theme = this.theme === 'light' ? 'dark' : 'light'
      try {
        localStorage.setItem('neqstron-theme', this.theme)
      } catch (error: unknown) {
        if (!isStorageException(error)) throw error
      }
    },
    closeMobileNavigation() {
      this.mobileNavigationOpen = false
    },
  },
})
