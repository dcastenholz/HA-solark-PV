import type { HomeAssistant } from 'custom-card-helpers';

import type { TimeOfUse } from '../types/time_of_use.js';

export type SavedConfigurations = {
	names: string[];
	descriptions: Record<string, string>;
};

export function getCurrentTimeOfUseSettings(
	hass: HomeAssistant,
	configEntryId: string,
): Promise<TimeOfUse> {
	return hass.callWS<TimeOfUse>({
		type: 'solark/get_current_time_of_use',
		entry_id: configEntryId,
	});
}

export function saveTimeOfUseSettings(
	hass: HomeAssistant,
	configEntryId: string,
	timeOfUse: TimeOfUse,
): Promise<void> {
	return hass.callWS({
		type: 'solark/save_time_of_use',
		entry_id: configEntryId,
		time_of_use: timeOfUse,
	});
}

export function listTimeOfUseConfigurations(
	hass: HomeAssistant,
	configEntryId: string,
): Promise<SavedConfigurations> {
	return hass.callWS<SavedConfigurations>({
		type: 'solark/list_time_of_use',
		entry_id: configEntryId,
	});
}

export function storeTimeOfUseConfiguration(
	hass: HomeAssistant,
	configEntryId: string,
	name: string,
	description: string,
	timeOfUse: TimeOfUse,
): Promise<void> {
	return hass.callWS({
		type: 'solark/store_time_of_use',
		entry_id: configEntryId,
		name,
		description,
		time_of_use: timeOfUse,
	});
}

export function loadTimeOfUseConfiguration(
	hass: HomeAssistant,
	configEntryId: string,
	name: string,
): Promise<TimeOfUse> {
	return hass.callWS<TimeOfUse>({
		type: 'solark/load_time_of_use',
		entry_id: configEntryId,
		name,
	});
}
