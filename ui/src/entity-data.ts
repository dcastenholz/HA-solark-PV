export type EntityDataEntry = {
	entity_id: string;
	domain: string;
	translation_key: string | null;
};

export type EntityTranslations = Record<string, Record<string, Record<string, string>>>;

export type EntityDataResponse = {
	entities: EntityDataEntry[];
	translations: EntityTranslations;
};
