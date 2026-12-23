import Aura from "@primeuix/themes/aura";
import { createPinia } from "pinia";
import PrimeVue from "primevue/config";
import { createApp } from "vue";

import App from "./App.vue";
import { router } from "./router";
import "./style.css";

document.documentElement.classList.add("app-dark");

function start() {
  const app = createApp(App);
  app.config.errorHandler = (error) => {
    console.error(error);
  };
  app.use(createPinia());
  app.use(router);
  app.use(PrimeVue, {
    theme: {
      preset: Aura,
      options: {
        darkModeSelector: "html.app-dark",
      },
    },
  });
  app.mount("#app");
}

start();
