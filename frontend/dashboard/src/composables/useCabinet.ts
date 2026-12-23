import type { components } from "api-client";
import { onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";

import { useAuthStore } from "../stores/useAuthStore";

export function useCabinet(loadPage?: () => Promise<Response>) {
  const auth = useAuthStore();
  const router = useRouter();
  const trainer = ref<components["schemas"]["TrainerDetailResponse"] | null>(null);
  const failed = ref(false);
  let active = true;

  async function leave() {
    active = false;
    auth.logout();
    await router.push({ name: "HomeView" });
  }

  async function load() {
    failed.value = false;
    try {
      const result = await auth.loadTrainer();
      if (!active) return;
      if (!result.data) {
        if ([401, 403].includes(result.response.status)) return leave();
        failed.value = true;
        return;
      }
      trainer.value = result.data;
      if (loadPage) {
        const response = await loadPage();
        if (!active) return;
        if ([401, 403].includes(response.status)) return leave();
        failed.value = response.status !== 200;
      }
    } catch {
      failed.value = true;
    }
  }

  onMounted(load);
  onUnmounted(() => {
    active = false;
  });
  return { trainer, failed, load, leave };
}
