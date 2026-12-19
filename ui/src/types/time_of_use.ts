export interface BatterySettings {
    battery_measurement_mode: number;
    max_charge_power: number;
    max_sell_power: number;
}

export interface TimeOfUseEnabled {
    enabled: boolean;
    monday_enabled: boolean;
    tuesday_enabled: boolean;
    wednesday_enabled: boolean;
    thursday_enabled: boolean;
    friday_enabled: boolean;
    saturday_enabled: boolean;
    sunday_enabled: boolean;
}

export interface TimeOfUsePeriod {
    period: number;
    time: number;
    power: number;
    voltage: number;
    soc: number;
    charge_sell: number;
}

export interface TimeOfUse {
    enabled: TimeOfUseEnabled;
    battery_settings: BatterySettings;
    periods: TimeOfUsePeriod[];
}