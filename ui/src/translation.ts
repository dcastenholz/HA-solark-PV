import type { HomeAssistant } from "custom-card-helpers";

export type SolArkLocalize = Awaited<
    ReturnType<HomeAssistant["loadBackendTranslation"]>
>;

export type SolArkTranslationCategory =
    | "ui_panel"
    | "entity"
    | "options";

const TRANSLATION_PREFIX = "component.solark";

export function solArkTranslationKey(
    category: SolArkTranslationCategory,
    key: string,
): string {
    return `${TRANSLATION_PREFIX}.${category}.${key}`;
}

export function solArkTranslate(
    localize: SolArkLocalize | undefined,
    category: SolArkTranslationCategory,
    key: string,
    fallback: string,
    values?: Record<string, string | number>,
): string {
    const translationKey = solArkTranslationKey(category, key);
    const translated = localize?.(translationKey, values);

    if (translated && translated !== translationKey) {
        return translated;
    }

    return fallback.replace(
        /\{(\w+)\}/g,
        (_match: string, name: string): string =>
            String(values?.[name] ?? `{${name}}`),
    );
}