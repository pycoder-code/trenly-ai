import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it, vi } from "vitest";
import { useAuthStore } from "./useAuthStore";

afterEach(() => vi.unstubAllGlobals());

it("читает причину отказа из разобранного ответа openapi-fetch", async () => {
  setActivePinia(createPinia());
  const response = Response.json({ detail: "Проверьте номер телефона." }, { status: 401 });
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response));
  const result = await useAuthStore().login("123", "secret");
  expect(response.bodyUsed).toBe(true);
  expect(result).toEqual({ ok: false, detail: "Проверьте номер телефона." });
});
