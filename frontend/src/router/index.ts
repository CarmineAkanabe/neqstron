import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: () => import('../layouts/AppShell.vue'),
      children: [
        {
          path: '',
          name: 'overview',
          component: () => import('../pages/OverviewPage.vue'),
          meta: { title: 'Overview' },
        },
        {
          path: 'history',
          name: 'history',
          component: () => import('../pages/HistoryPage.vue'),
          meta: { title: 'History & trends' },
        },
        {
          path: 'runs/:id',
          name: 'run-detail',
          component: () => import('../pages/RunDetailPage.vue'),
          meta: { title: 'Run details' },
        },
        {
          path: ':pathMatch(.*)*',
          name: 'not-found',
          component: () => import('../pages/NotFoundPage.vue'),
          meta: { title: 'Page not found' },
        },
      ],
    },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

export default router
