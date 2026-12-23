import { createRouter, createWebHistory, type RouterHistory } from "vue-router";

import { useAuthStore } from "./stores/useAuthStore";
import ClientListView from "./views/ClientListView.vue";
import DashboardView from "./views/DashboardView.vue";
import HomeView from "./views/HomeView.vue";

export function createDashboardRouter(history: RouterHistory = createWebHistory()) {
  const router = createRouter({
    history,
    routes: [
      { path: "/", name: "HomeView", component: HomeView, meta: { public: true } },
      { path: "/dashboard", name: "DashboardView", component: DashboardView },
      { path: "/clients", name: "ClientListView", component: ClientListView },
    ],
  });

  router.beforeEach(async (to) => {
    const auth = useAuthStore();
    if (auth.accessToken || (to.meta.public && to.query.retry)) return true;
    try {
      if ((await auth.restore()) || to.meta.public) return true;
      return { name: "HomeView" };
    } catch {
      return { name: "HomeView", query: { retry: String(to.name) } };
    }
  });

  return router;
}

export const router = createDashboardRouter();
