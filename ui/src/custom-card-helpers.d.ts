import type { LocalizeFunc } from "custom-card-helpers";

declare module "custom-card-helpers" {
    interface HomeAssistant {
        loadBackendTranslation(
            category: string,
            integration?: string | string[],
            configFlow?: boolean,
        ): Promise<LocalizeFunc>;
    }
}