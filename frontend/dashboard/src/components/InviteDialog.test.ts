import { mount, flushPromises } from "@vue/test-utils";
import PrimeVue from "primevue/config";
import { expect, it, vi } from "vitest";
import InviteDialog from "./InviteDialog.vue";

it("предлагает ручное копирование при отказе браузера", async () => {
  const write = vi.spyOn(navigator.clipboard, "writeText").mockRejectedValueOnce(new Error());
  const wrapper = mount(InviteDialog, {
    props: { open: true, inviteLink: "https://t.me/example" },
    global: { plugins: [PrimeVue] },
  });
  try {
    await flushPromises();
    document.querySelector<HTMLButtonElement>(".copy")?.click();
    await flushPromises();
    expect(document.body.textContent).toContain("Скопируйте её вручную");
    expect(document.body.textContent).not.toContain("Скопировано");
  } finally {
    wrapper.unmount();
    write.mockRestore();
  }
});
