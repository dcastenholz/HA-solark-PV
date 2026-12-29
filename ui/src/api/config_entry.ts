import type { HomeAssistant } from 'custom-card-helpers';

import type { OptionsResponse } from '../option-types.js';
import { getOptions } from './options.js';

type EntityRegistryEntry = {
	entity_id: string;
	unique_id: string;
	platform: string;
	config_entry_id: string | null;
};

type HomeAssistantConfigEntry = {
	entry_id: string;
	domain: string;
	title: string;
};

export type SolArkPanelEntry = HomeAssistantConfigEntry &
	OptionsResponse & {
		optionEntityIds: Record<string, string | null>;
	};

/**
 * Retrieve all Sol-Ark configuration entries, their options, and option entity IDs.
 */
export async function getSolArkPanelEntries(hass: HomeAssistant): Promise<SolArkPanelEntry[]> {
	const entries = await hass.callWS<HomeAssistantConfigEntry[]>({
		type: 'config_entries/get',
		domain: 'solark',
	});

	if (!entries.length) {
		return [];
	}

	const entities = await hass.callWS<EntityRegistryEntry[]>({
		type: 'config/entity_registry/list',
	});

	return Promise.all(
		entries.map(async (entry): Promise<SolArkPanelEntry> => {
			const optionsResponse = await getOptions(hass, entry.entry_id);

			const optionEntityIds = Object.fromEntries(
				optionsResponse.definitions.map(({ key, type }) => {
					const entityDomain = type === 'number' ? 'number' : 'switch';

					const entity = entities.find(
						(candidate) =>
							candidate.config_entry_id === entry.entry_id &&
							candidate.platform === entry.domain &&
							candidate.unique_id === `${entry.entry_id}_${key}` &&
							candidate.entity_id.startsWith(`${entityDomain}.`),
					);

					return [key, entity?.entity_id ?? null];
				}),
			);

			return {
				...entry,
				...optionsResponse,
				optionEntityIds,
			};
		}),
	);
}
