import type { HomeAssistant } from 'custom-card-helpers';

import type { OptionsResponse } from '../option-types.js';

export function getOptions(hass: HomeAssistant, configEntryId: string): Promise<OptionsResponse> {
	return hass.callWS<OptionsResponse>({
		type: 'solark/get_options',
		entry_id: configEntryId,
	});
}

export function setNumberOption(
	hass: HomeAssistant,
	entityId: string,
	value: number,
): Promise<void> {
	return hass.callService('number', 'set_value', {
		entity_id: entityId,
		value,
	});
}

export function setBooleanOption(
	hass: HomeAssistant,
	entityId: string,
	value: boolean,
): Promise<void> {
	return hass.callService('switch', value ? 'turn_on' : 'turn_off', { entity_id: entityId });
}
