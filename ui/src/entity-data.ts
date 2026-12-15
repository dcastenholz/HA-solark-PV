import type { HomeAssistant } from "custom-card-helpers";

export type EntityDataEntry = {
    entity_id: string;
    domain: string;
    translation_key: string | null;
};

export type EntityTranslations = Record<
    string,
    Record<string, Record<string, string>>
>;

export type EntityDataResponse = {
    entities: EntityDataEntry[];
    translations: EntityTranslations;
};

/**
 * Retrieve Sol-Ark entity metadata and replacement translations.
 */
export async function getEntityData(
    hass: HomeAssistant,
    entryId: string,
): Promise<EntityDataResponse> {
    return hass.callWS<EntityDataResponse>({
        type: "solark/entity_data",
        entry_id: entryId,
    });
}