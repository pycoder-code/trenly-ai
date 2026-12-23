import type { components } from "api-client";
import { createApiClient } from "api-client";
import { defineStore } from "pinia";
import { ref } from "vue";

const refreshStorageKey = "trenly-trainer-refresh-token";
const refusal = "Неверные учётные данные.";

type TokenPair = components["schemas"]["TrainerAuthResponse"];

type CallResult<T> = {
  data?: T;
  response: Response;
};

export const useAuthStore = defineStore("auth", () => {
  const accessToken = ref<string | null>(null);
  const refreshToken = ref<string | null>(localStorage.getItem(refreshStorageKey));
  const client = createApiClient("", () => accessToken.value);
  let session = 0;
  let pendingRestore: Promise<boolean> | null = null;

  function persist(pair: TokenPair) {
    accessToken.value = pair.access_token;
    refreshToken.value = pair.refresh_token;
    localStorage.setItem(refreshStorageKey, pair.refresh_token);
  }

  function logout() {
    session++;
    pendingRestore = null;
    accessToken.value = null;
    refreshToken.value = null;
    localStorage.removeItem(refreshStorageKey);
  }

  function refusalDetail(body: unknown) {
    if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string" && body.detail) {
      return body.detail;
    }
    return refusal;
  }

  async function login(phone: string, password: string) {
    const result = await client.POST("/api/access-tokens", { body: { phone, password } });
    if (result.response.status === 201 && result.data) {
      session++;
      pendingRestore = null;
      persist(result.data);
      return { ok: true as const };
    }
    return {
      ok: false as const,
      detail: result.response.status >= 500 ? "Сервер недоступен. Попробуйте снова." : refusalDetail(result.error),
    };
  }

  async function refresh() {
    if (!refreshToken.value) {
      return false;
    }
    const current = session;
    const result = await client.POST("/api/refresh-tokens", {
      body: { refresh_token: refreshToken.value },
    });
    if (current !== session) return false;
    if (result.response.status === 201 && result.data) {
      persist(result.data);
      return true;
    }
    if (![400, 401, 403].includes(result.response.status)) throw new Error("Не удалось обновить сессию");
    logout();
    return false;
  }

  function renew() {
    if (!pendingRestore) {
      const request = refresh().finally(() => {
        if (pendingRestore === request) pendingRestore = null;
      });
      pendingRestore = request;
    }
    return pendingRestore;
  }

  function restore() {
    return accessToken.value ? Promise.resolve(true) : renew();
  }

  async function authorized<T>(run: () => Promise<CallResult<T>>) {
    const current = session;
    const token = accessToken.value;
    const first = await run();
    if (current !== session || first.response.status !== 401) {
      return first;
    }
    // Поздний 401 может относиться к уже заменённой паре.
    if (token === accessToken.value && !(await renew())) {
      return first;
    }
    return current === session ? run() : first;
  }

  function loadTrainer() {
    return authorized(() => client.GET("/api/trainers/me"));
  }

  function loadClients() {
    return authorized(() => client.GET("/api/clients"));
  }

  return { accessToken, login, logout, restore, loadTrainer, loadClients };
});
