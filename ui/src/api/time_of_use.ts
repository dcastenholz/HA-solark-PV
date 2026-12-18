import type { HomeAssistant } from "custom-card-helpers";

import type { TimeOfUse } from "../types/time_of_use.js";

export function getTimeOfUseSettings(
    hass: HomeAssistant,
    configEntryId: string,
): Promise<TimeOfUse> {
    return hass.callWS<TimeOfUse>({
        type: "solark/get_time_of_use",
        entry_id: configEntryId,
    });
}

export function setTimeOfUseSettings(
    hass: HomeAssistant,
    configEntryId: string,
    time_of_use: TimeOfUse,
): Promise<void> {
    return hass.callWS({
        type: "solark/set_time_of_use",
        entry_id: configEntryId,
        time_of_use,
    });
}