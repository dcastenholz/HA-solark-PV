import { LitElement, html, css } from 'lit';
import { property, state } from 'lit/decorators.js';

import type { HomeAssistant } from 'custom-card-helpers';

import {
	solArkTranslate,
	type SolArkLocalize,
	type SolArkTranslationCategory,
} from '../translation.js';

import {
	getCurrentTimeOfUseSettings,
	listTimeOfUseConfigurations,
	loadTimeOfUseConfiguration,
	saveTimeOfUseSettings,
	storeTimeOfUseConfiguration,
} from '../api/time_of_use.js';

import type { TimeOfUse } from '../types/time_of_use.js';

import { solarkStyles } from '../styles/solark.styles.js';
import { solArkTimeOfUseStyles } from '../styles/solark-time-of-use.styles.js';

import './solark-time-of-use-enabled.js';
import './solark-time-of-use-period.js';

import type { TimeOfUseEnabledChange } from './solark-time-of-use-enabled.js';
import type { TimeOfUsePeriodChange } from './solark-time-of-use-period.js';

type TimeOfUseTranslations = Partial<Record<SolArkTranslationCategory, SolArkLocalize>>;

export class SolArkTimeOfUse extends LitElement {
	@property({ attribute: false })
	public hass!: HomeAssistant;

	@property()
	public configEntryId!: string;

	@property({ type: Boolean })
	public active = false;

	@property({ type: Boolean })
	public readOnly = false;

	@state()
	private _translations: TimeOfUseTranslations = {};

	@state()
	private _original?: TimeOfUse;

	@state()
	private _draft?: TimeOfUse;

	@state()
	private _loading = false;

	@state()
	private _saving = false;

	@state()
	private _error?: string;

	@state()
	private _savedNames: string[] = [];

	@state()
	private _savedDescriptions: Record<string, string> = {};

	@state()
	private _selectedSavedName = '';

	@state()
	private _storeName = '';

	@state()
	private _storeDescription = '';

	@state()
	private _storageBusy = false;

	@state()
	private _storageError?: string;

	private _translationLanguage?: string;

	private _requestId = 0;
	private _configurationRequestId = 0;
	private _storageOperationId = 0;

	protected updated(changed: Map<string, unknown>): void {
		const entryChanged = changed.has('configEntryId');
		const becameActive = changed.has('active') && this.active;

		if (entryChanged) {
			// Invalidate outstanding requests for the previous entry.
			this._requestId++;
			this._configurationRequestId++;
			this._storageOperationId++;

			this._original = undefined;
			this._draft = undefined;
			this._error = undefined;
			this._loading = false;
			this._saving = false;

			this._savedNames = [];
			this._savedDescriptions = {};
			this._selectedSavedName = '';
			this._storageError = undefined;
			this._storageBusy = false;

			this._storeName = '';
			this._storeDescription = '';
		}

		if (this.active && (entryChanged || becameActive)) {
			void this._load();
			void this._loadConfigurations();
		}

		if (changed.has('hass') && this.hass && this._translationLanguage !== this.hass.language) {
			void this._loadTranslations();
		}
	}

	private async _loadTranslations(): Promise<void> {
		const language = this.hass.language;

		try {
			const [uiPanel, entity] = await Promise.all([
				this.hass.loadBackendTranslation('ui_panel', 'solark'),
				this.hass.loadBackendTranslation('entity', 'solark'),
			]);

			if (this.hass.language !== language) return;

			this._translations = {
				ui_panel: uiPanel,
				entity,
			};

			this._translationLanguage = language;
		} catch (error) {
			console.error('[SolArk Time of Use] Could not load translations:', error);
		}
	}

	private _t(
		category: SolArkTranslationCategory,
		key: string,
		fallback: string,
		values?: Record<string, string | number>,
	): string {
		return solArkTranslate(this._translations[category], category, key, fallback, values);
	}

	private _getErrorMessage(error: unknown): string {
		if (error instanceof Error) {
			return error.message;
		}

		if (
			typeof error === 'object' &&
			error !== null &&
			'message' in error &&
			typeof error.message === 'string'
		) {
			return error.message;
		}

		return String(error);
	}

	private _copySettings(settings: TimeOfUse): TimeOfUse {
		return {
			...settings,
			enabled: {
				...settings.enabled,
			},
			battery_settings: {
				...settings.battery_settings,
			},
			periods: settings.periods.map((period) => ({
				...period,
			})),
		};
	}

	private async _load(): Promise<void> {
		if (!this.active || !this.hass || !this.configEntryId || this._storageBusy) {
			return;
		}

		const requestId = ++this._requestId;
		const configEntryId = this.configEntryId;

		this._loading = true;
		this._error = undefined;

		try {
			const settings = await getCurrentTimeOfUseSettings(this.hass, configEntryId);

			if (requestId !== this._requestId || configEntryId !== this.configEntryId) {
				return;
			}

			this._original = this._copySettings(settings);
			this._draft = this._copySettings(settings);
		} catch (error) {
			if (requestId !== this._requestId || configEntryId !== this.configEntryId) {
				return;
			}

			this._error = this._t(
				'ui_panel',
				'solark_time_of_use.load_failed',
				'Could not load Time of Use settings.',
				{ error: this._getErrorMessage(error) },
			);

			console.error('[SolArk Time of Use] Load failed:', error);
		} finally {
			if (requestId === this._requestId) {
				this._loading = false;
			}
		}
	}

	private _updateEnabled(event: CustomEvent<TimeOfUseEnabledChange>): void {
		if (!this._draft || this.readOnly || this._saving || this._loading || this._storageBusy) {
			return;
		}

		const { field, value } = event.detail;

		this._draft = {
			...this._draft,
			enabled: {
				...this._draft.enabled,
				[field]: value,
			},
		};

		this._error = undefined;
	}

	private _updatePeriod(event: CustomEvent<TimeOfUsePeriodChange>): void {
		if (!this._draft || this.readOnly || this._saving || this._loading || this._storageBusy) {
			return;
		}

		const { period, field, value } = event.detail;

		this._draft = {
			...this._draft,
			periods: this._draft.periods.map((item) =>
				item.period === period ? { ...item, [field]: value } : item,
			),
		};

		this._error = undefined;
	}

	private get _hasChanges(): boolean {
		return (
			this._original !== undefined &&
			this._draft !== undefined &&
			JSON.stringify(this._original) !== JSON.stringify(this._draft)
		);
	}

	private async _loadConfigurations(): Promise<void> {
		const requestId = ++this._configurationRequestId;
		const configEntryId = this.configEntryId;

		if (!this.hass || !configEntryId) return;

		try {
			const result = await listTimeOfUseConfigurations(this.hass, configEntryId);

			if (requestId !== this._configurationRequestId || configEntryId !== this.configEntryId) {
				return;
			}

			this._savedNames = result.names;
			this._savedDescriptions = result.descriptions;
			this._selectedSavedName = result.names[0] ?? '';
			this._storageError = undefined;
		} catch (error) {
			if (requestId !== this._configurationRequestId || configEntryId !== this.configEntryId) {
				return;
			}

			this._storageError = this._getErrorMessage(error);

			console.error('[SolArk Time of Use] Could not list saved configurations:', error);
		}
	}

	private _selectSavedConfiguration(event: CustomEvent<{ value: string }>): void {
		this._selectedSavedName = event.detail.value;
	}

	private async _storeConfiguration(): Promise<void> {
		const name = this._storeName.trim();

		if (!name || !this._draft || this._storageBusy || !this.hass || !this.configEntryId) {
			return;
		}

		const configEntryId = this.configEntryId;
		const requestId = ++this._storageOperationId;
		const settings = this._copySettings(this._draft);

		this._storageBusy = true;
		this._storageError = undefined;

		try {
			await storeTimeOfUseConfiguration(
				this.hass,
				configEntryId,
				name,
				this._storeDescription.trim(),
				settings,
			);

			if (requestId !== this._storageOperationId || configEntryId !== this.configEntryId) {
				return;
			}

			this._storeName = '';
			this._storeDescription = '';

			await this._loadConfigurations();
		} catch (error) {
			if (requestId !== this._storageOperationId || configEntryId !== this.configEntryId) {
				return;
			}

			this._storageError = this._getErrorMessage(error);

			console.error('[SolArk Time of Use] Could not store configuration:', error);
		} finally {
			if (requestId === this._storageOperationId) {
				this._storageBusy = false;
			}
		}
	}

	private async _loadStoredConfiguration(): Promise<void> {
		if (!this._selectedSavedName || this._storageBusy || !this.hass || !this.configEntryId) {
			return;
		}

		const configEntryId = this.configEntryId;
		const requestId = ++this._storageOperationId;
		const name = this._selectedSavedName;

		this._storageBusy = true;
		this._storageError = undefined;

		try {
			const settings = await loadTimeOfUseConfiguration(this.hass, configEntryId, name);

			if (requestId !== this._storageOperationId || configEntryId !== this.configEntryId) {
				return;
			}

			this._draft = this._copySettings(settings);
			this._error = undefined;
		} catch (error) {
			if (requestId !== this._storageOperationId || configEntryId !== this.configEntryId) {
				return;
			}

			this._storageError = this._getErrorMessage(error);

			console.error('[SolArk Time of Use] Could not load stored configuration:', error);
		} finally {
			if (requestId === this._storageOperationId) {
				this._storageBusy = false;
			}
		}
	}

	private async _save(): Promise<void> {
		if (
			this.readOnly ||
			!this.hass ||
			!this.configEntryId ||
			!this._draft ||
			this._saving ||
			this._loading ||
			this._storageBusy ||
			!this._hasChanges
		) {
			return;
		}

		const configEntryId = this.configEntryId;
		const requestId = this._requestId;
		const settings = this._copySettings(this._draft);

		this._saving = true;
		this._error = undefined;

		try {
			await saveTimeOfUseSettings(this.hass, configEntryId, settings);

			if (requestId !== this._requestId || configEntryId !== this.configEntryId) {
				return;
			}
		} catch (error) {
			if (requestId !== this._requestId || configEntryId !== this.configEntryId) {
				return;
			}

			this._error = this._t(
				'ui_panel',
				'solark_time_of_use.save_error',
				'Could not save Time of Use settings: {error}',
				{ error: this._getErrorMessage(error) },
			);

			console.error('[SolArk Time of Use] Save failed:', error);
			return;
		} finally {
			if (requestId === this._requestId) {
				this._saving = false;
			}
		}

		if (requestId === this._requestId) {
			await this._load();
		}
	}

	private async _cancel(): Promise<void> {
		if (this._saving || this._loading || this._storageBusy) return;

		await this._load();
	}

	protected render() {
		const controlsDisabled = this._saving || this._loading || this._storageBusy;

		if (this._loading && !this._draft) {
			return html`
				<div class="message">
					${this._t('ui_panel', 'solark_time_of_use.loading', 'Loading Time of Use settings…')}
				</div>
			`;
		}

		if (!this._draft) {
			return html`
				<div class="error">
					${this._error ??
					this._t('ui_panel', 'solark_time_of_use.load_failed', 'Could not load Time of Use settings.')}
					<ha-button .disabled=${controlsDisabled} @click=${() => this._load()}>
						${this._t('ui_panel', 'solark_time_of_use.retry', 'Retry')}
					</ha-button>
				</div>
			`;
		}

		return html`
			<ha-card header=${this._t('ui_panel', 'solark_time_of_use.title', 'Time of Use Settings')}>
				<div class="content">
					${this.readOnly
						? html`
								<div class="read-only-notice" role="status">
									<ha-icon icon="mdi:lock-outline"></ha-icon>
									<span>
										${this._t(
											'ui_panel',
											'solark_time_of_use.read_only',
											'Register writing is disabled. These settings cannot be changed on the inverter.',
										)}
									</span>
								</div>
							`
						: html`
								<div class="top-actions">
									<ha-button
										id="save-time-of-use"
										.disabled=${controlsDisabled || !this._hasChanges}
										@click=${() => this._save()}
									>
										${this.hass.localize('ui.common.save')}
									</ha-button>

									<ha-tooltip for="save-time-of-use">
										${this._t(
											'ui_panel',
											'solark_time_of_use.save_tooltip',
											'Save these settings to the inverter.',
										)}
									</ha-tooltip>

									<ha-button .disabled=${controlsDisabled} @click=${() => this._cancel()}>
										${this.hass.localize('ui.common.cancel')}
									</ha-button>
								</div>
							`}

					<solark-time-of-use-enabled
						.enabled=${this._draft.enabled}
						.disabled=${controlsDisabled}
						.readOnly=${this.readOnly}
						.translations=${this._translations}
						@enabled-changed=${this._updateEnabled}
					></solark-time-of-use-enabled>

					<div class="mode">
						${this._t('ui_panel', 'solark_time_of_use.battery_measurement', 'Battery measurement:')}
						<strong>
							${this._t(
								'entity',
								`sensor.battery_measurement_mode_values.state.${this._draft.battery_settings.battery_measurement_mode}`,
								String(this._draft.battery_settings.battery_measurement_mode),
							)}
						</strong>
					</div>

					${this._draft.periods.map(
						(period) => html`
							<solark-time-of-use-period
								.period=${period}
								.measureMode=${this._draft!.battery_settings.battery_measurement_mode}
								.disabled=${controlsDisabled}
								.readOnly=${this.readOnly}
								.translations=${this._translations}
								@period-changed=${this._updatePeriod}
							></solark-time-of-use-period>
						`,
					)}
					${this._error ? html` <div class="error">${this._error}</div> ` : ''}

					<div class="saved-configurations">
						<div class="saved-configurations-title">
							${this._t('ui_panel', 'solark_time_of_use.saved_configurations', 'Saved Configurations')}
						</div>

						<div class="storage-row">
							<ha-input
								label=${this._t('ui_panel', 'solark_time_of_use.configuration_name', 'Configuration name')}
								.value=${this._storeName}
								.disabled=${controlsDisabled}
								@input=${(event: Event) => {
									const field = event.currentTarget as HTMLElement & {
										value: string;
									};

									this._storeName = field.value;
								}}
							></ha-input>

							<ha-button
								.disabled=${!this._storeName.trim() || controlsDisabled}
								@click=${() => this._storeConfiguration()}
							>
								${this._t('ui_panel', 'solark_time_of_use.store', 'Store')}
							</ha-button>
						</div>

						<div class="storage-row">
							<ha-input
								label=${this._t(
									'ui_panel',
									'solark_time_of_use.configuration_description',
									'Configuration description',
								)}
								.value=${this._storeDescription}
								.disabled=${controlsDisabled}
								@input=${(event: Event) => {
									const field = event.currentTarget as HTMLElement & {
										value: string;
									};

									this._storeDescription = field.value;
								}}
							></ha-input>
						</div>

						<div class="storage-row">
							<ha-select
								label=${this._t(
									'ui_panel',
									'solark_time_of_use.saved_configuration',
									'Saved configuration',
								)}
								.options=${this._savedNames.map((name) => {
									const description = this._savedDescriptions[name]?.trim();

									return {
										value: name,
										label: description ? `${name} — ${description}` : name,
									};
								})}
								.value=${this._selectedSavedName}
								.disabled=${!this._savedNames.length || controlsDisabled}
								@selected=${this._selectSavedConfiguration}
								@closed=${(event: Event) => event.stopPropagation()}
							></ha-select>

							<ha-button
								.disabled=${!this._selectedSavedName || controlsDisabled}
								@click=${() => this._loadStoredConfiguration()}
							>
								${this._t('ui_panel', 'solark_time_of_use.load', 'Load')}
							</ha-button>
						</div>

						${this._storageError ? html` <div class="error">${this._storageError}</div> ` : ''}
					</div>
				</div>
			</ha-card>
		`;
	}

	static styles = [
		solarkStyles,
		solArkTimeOfUseStyles,
		css`
			.top-actions {
				display: flex;
				justify-content: flex-end;
				align-items: center;
				gap: 8px;
				margin-bottom: 16px;
			}

			.read-only-notice {
				display: flex;
				align-items: center;
				gap: 8px;
				margin-bottom: 16px;
				padding: 10px 12px;
				border: 1px solid var(--divider-color);
				border-radius: var(--ha-card-border-radius, 12px);
				background: var(--secondary-background-color);
				color: var(--secondary-text-color);
				font-size: var(--ha-font-size-s);
			}

			.read-only-notice ha-icon {
				flex: 0 0 auto;
				color: var(--secondary-text-color);
			}
		`,
	];
}

if (!customElements.get('solark-time-of-use')) {
	customElements.define('solark-time-of-use', SolArkTimeOfUse);
}
