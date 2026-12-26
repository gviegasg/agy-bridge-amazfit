import { BaseApp } from "@zeppos/zml/base-app";

App(
  BaseApp({
    globalData: {
      lastStatus: null,
      lastSyncAt: null,
      hapticsEnabled: true,
      autoPollEnabled: true,
    },

    onCreate() {
      // Estado inicial em memoria para compartilhar entre paginas do GTS 4
    },

    onDestroy() {
      // Limpeza de ciclo de vida do aplicativo
    },
  })
);
