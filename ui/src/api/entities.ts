import type { HomeAssistant } from 'custom-card-helpers';

import type { EntityDataResponse } from '../entity-data.js';

/**
 * Retrieve entity metadata and replacement translations.
 */
export function getEntityData(hass: HomeAssistant, entryId: string): Promise<EntityDataResponse> {
	return hass.callWS<EntityDataResponse>({
		type: 'solark/entity_data',
		entry_id: entryId,
	});
}
