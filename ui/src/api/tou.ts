import type { HomeAssistant } from "custom-card-helpers";

import {
    BATTERY_MEASUREMENT_MODES,
    CHARGE_SELL_VALUES,
    type TouPeriod,
    type TouResponse,
} from "../types/tou.js";

const TOU_PERIOD_COUNT = 6;

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isTouPeriod(value: unknown): value is TouPeriod {
    if (!isRecord(value)) return false;

    return (
        typeof value.period === "number" &&
        Number.isInteger(value.period) &&
        typeof value.time === "number" &&
        Number.isFinite(value.time) &&
        typeof value.power === "number" &&
        Number.isFinite(value.power) &&
        typeof value.voltage === "number" &&
        Number.isFinite(value.voltage) &&
        typeof value.soc === "number" &&
        Number.isFinite(value.soc) &&
        typeof value.charge_sell === "number" &&
        Number.isInteger(value.charge_sell) &&
        CHARGE_SELL_VALUES.some((valid) => valid === value.charge_sell)
    );
}

function isTouPeriods(value: unknown): value is TouPeriod[] {
    return (
        Array.isArray(value) &&
        value.length === TOU_PERIOD_COUNT &&
        value.every(
            (period, index) =>
                isTouPeriod(period) && period.period === index + 1,
        )
    );
}

function isTouSettings(value: unknown): boolean {
    if (!isRecord(value)) return false;

    return (
        typeof value.enabled === "boolean" &&
        typeof value.battery_measurement_mode === "number" &&
        BATTERY_MEASUREMENT_MODES.some(
            (validMode) => validMode === value.battery_measurement_mode,
        ) &&
        isTouPeriods(value.periods)
    );
}

export function isTouResponse(value: unknown): value is TouResponse {
    if (!isRecord(value)) return false;

    return (
        typeof value.enabled === "boolean" &&
        typeof value.battery_measurement_mode === "number" &&
        BATTERY_MEASUREMENT_MODES.some(
            (validMode) => validMode === value.battery_measurement_mode,
        ) &&
        isTouPeriods(value.periods) &&
        isTouSettings(value.current) &&
        isTouSettings(value.draft) &&
        typeof value.is_dirty === "boolean" &&
        typeof value.is_saving === "boolean"
    );
}

export async function getTouSettings(
    hass: HomeAssistant,
    configEntryId: string,
): Promise<unknown> {
    return hass.callWS({
        type: "solark/get_tou",
        entry_id: configEntryId,
    });
}

export async function setTouSettings(
    hass: HomeAssistant,
    configEntryId: string,
    periods: TouPeriod[],
): Promise<unknown> {
    return hass.callWS({
        type: "solark/set_tou",
        entry_id: configEntryId,
        periods: periods.map((period) => ({ ...period })),
    });
}

export async function resetTouSettings(
    hass: HomeAssistant,
    configEntryId: string,
): Promise<unknown> {
    return hass.callWS({
        type: "solark/reset_tou",
        entry_id: configEntryId,
    });
}