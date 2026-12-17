export interface TouPeriod {
    period: number;
    time: number;
    power: number;
    voltage: number;
    soc: number;
    charge_sell: number;
}

export interface TouSettings {
    enabled: boolean;
    battery_measurement_mode: number;
    periods: TouPeriod[];
}

export interface TouResponse {
    periods: TouPeriod[];
    enabled: boolean;
    battery_measurement_mode: number;
    current: TouSettings;
    draft: TouSettings;
    is_dirty: boolean;
    is_saving: boolean;
}

export const CHARGE_SELL_VALUES = [0, 1, 2, 3] as const;

export const BATTERY_MEASUREMENT_MODES = [0, 1, 2] as const;

export type TouPeriodField = keyof Omit<TouPeriod, "period">;

export interface TouPeriodChange {
    period: number;
    field: TouPeriodField;
    value: number;
}