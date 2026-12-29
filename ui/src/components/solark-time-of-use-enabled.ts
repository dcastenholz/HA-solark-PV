import { LitElement, html, css } from 'lit';
import { property } from 'lit/decorators.js';

import { solarkStyles } from '../styles/solark.styles.js';

import type { SolArkLocalize, SolArkTranslationCategory } from '../translation.js';

import { solArkTranslate } from '../translation.js';

import type { TimeOfUse } from '../types/time_of_use.js';

type TimeOfUseTranslations = Partial<Record<SolArkTranslationCategory, SolArkLocalize>>;

type TimeOfUseEnabled = TimeOfUse['enabled'];

type TimeOfUseEnabledField = keyof TimeOfUseEnabled;

type WeekdayField = Exclude<TimeOfUseEnabledField, 'enabled'>;

export interface TimeOfUseEnabledChange {
	field: TimeOfUseEnabledField;
	value: boolean;
}

const WEEKDAYS: {
	field: WeekdayField;
	key: string;
	fallback: string;
}[] = [
	{ field: 'monday_enabled', key: 'monday', fallback: 'Monday' },
	{ field: 'tuesday_enabled', key: 'tuesday', fallback: 'Tuesday' },
	{ field: 'wednesday_enabled', key: 'wednesday', fallback: 'Wednesday' },
	{ field: 'thursday_enabled', key: 'thursday', fallback: 'Thursday' },
	{ field: 'friday_enabled', key: 'friday', fallback: 'Friday' },
	{ field: 'saturday_enabled', key: 'saturday', fallback: 'Saturday' },
	{ field: 'sunday_enabled', key: 'sunday', fallback: 'Sunday' },
];

export class SolArkTimeOfUseEnabled extends LitElement {
	@property({ attribute: false })
	public enabled!: TimeOfUseEnabled;

	@property({ attribute: false })
	public translations: TimeOfUseTranslations = {};

	/**
	 * Whether settings are displayed as read-only.
	 */
	@property({ type: Boolean, attribute: 'read-only' })
	public readOnly = false;

	@property({ type: Boolean })
	public disabled = false;

	private _t(category: SolArkTranslationCategory, key: string, fallback: string): string {
		return solArkTranslate(this.translations[category], category, key, fallback);
	}

	private _emitChange(field: TimeOfUseEnabledField, value: boolean): void {
		if (this.disabled || this.readOnly) return;

		this.dispatchEvent(
			new CustomEvent<TimeOfUseEnabledChange>('enabled-changed', {
				detail: {
					field,
					value,
				},
				bubbles: true,
				composed: true,
			}),
		);
	}

	private _renderMasterSwitch() {
		const label = this._t('ui_panel', 'solark_time_of_use.enabled', 'Enable Time of Use');

		if (this.readOnly) {
			const state = this.enabled.enabled
				? this._t('ui_panel', 'common.on', 'On')
				: this._t('ui_panel', 'common.off', 'Off');

			return html`
				<div class="readonly-switch" role="img" aria-label="${label}: ${state}">
					<span class="switch-track ${this.enabled.enabled ? 'on' : 'off'}">
						<span class="switch-thumb"></span>
					</span>
					<span class="switch-state">${state}</span>
				</div>
			`;
		}

		return html`
			<ha-switch
				.checked=${this.enabled.enabled}
				.disabled=${this.disabled}
				aria-label=${label}
				@change=${(event: Event) => {
					const target = event.currentTarget as HTMLElement & {
						checked: boolean;
					};

					this._emitChange('enabled', target.checked);
				}}
			></ha-switch>
		`;
	}

	private _renderWeekday(field: WeekdayField, key: string, fallback: string) {
		const active = this.enabled[field];
		const label = this._t('ui_panel', `solark_time_of_use.${key}`, fallback);

		if (this.readOnly) {
			return html`
				<span
					class="readonly-day ${active ? 'active' : 'inactive'}"
					role="img"
					aria-label="${label}: ${active ? 'Active' : 'Inactive'}"
				>
					${label}
				</span>
			`;
		}

		return html`
			<ha-button
				.appearance=${active ? 'accent' : 'filled'}
				.disabled=${this.disabled}
				aria-pressed=${String(active)}
				@click=${() => this._emitChange(field, !active)}
			>
				${label}
			</ha-button>
		`;
	}

	protected render() {
		if (!this.enabled) return html``;

		return html`
			<section class="enabled ${this.readOnly ? 'read-only' : ''}">
				<div class="master">
					<span class="master-label">
						${this._t('ui_panel', 'solark_time_of_use.enabled', 'Enable Time of Use')}
					</span>

					${this._renderMasterSwitch()}
					${this.readOnly
						? html`
								<span class="readonly-indicator">
									<ha-icon icon="mdi:lock-outline"></ha-icon>
									<span>Read only</span>
								</span>
							`
						: ''}
				</div>

				<div class="weekdays-label">
					${this._t('ui_panel', 'solark_time_of_use.active_days', 'Active Days')}
				</div>

				<div class="weekdays">
					${WEEKDAYS.map(({ field, key, fallback }) => this._renderWeekday(field, key, fallback))}
				</div>
			</section>
		`;
	}

	static styles = [
		solarkStyles,
		css`
			.enabled {
				padding: 12px 0;
				border-bottom: 1px solid var(--divider-color);
			}

			.master {
				display: flex;
				align-items: center;
				gap: 12px;
				padding-bottom: 16px;
			}

			.master-label {
				color: var(--primary-text-color);
				font-size: 14px;
			}

			.weekdays-label {
				margin-bottom: 10px;
				color: var(--primary-text-color);
				font-weight: 500;
			}

			.weekdays {
				display: grid;
				grid-template-columns: repeat(7, minmax(0, 1fr));
				gap: 8px;
			}

			.weekdays ha-button {
				width: 100%;
				min-width: 0;
				height: 40px;
				--ha-button-border-radius: 8px;
			}

			/* Read-only master switch */

			.readonly-switch {
				display: inline-flex;
				align-items: center;
				gap: 8px;
				color: var(--secondary-text-color);
			}

			.switch-track {
				position: relative;
				display: inline-flex;
				align-items: center;
				width: 36px;
				height: 20px;
				padding: 2px;
				border-radius: 12px;
				box-sizing: border-box;
				background: var(--disabled-color);
			}

			.switch-track.on {
				background: var(--state-active-color, var(--success-color));
				opacity: 0.65;
			}

			.switch-thumb {
				width: 16px;
				height: 16px;
				border-radius: 50%;
				background: var(--card-background-color);
				box-shadow: var(--ha-box-shadow-sm);
				transform: translateX(0);
				transition: transform 150ms ease;
			}

			.switch-track.on .switch-thumb {
				transform: translateX(16px);
			}

			.switch-state {
				font-size: 12px;
				font-weight: 500;
			}

			/* Read-only weekday indicators */

			.readonly-day {
				display: flex;
				align-items: center;
				justify-content: center;
				box-sizing: border-box;
				width: 100%;
				min-width: 0;
				height: 40px;
				padding: 0 4px;
				border: 1px solid var(--divider-color);
				border-radius: 8px;
				font-size: 13px;
				text-align: center;
				white-space: nowrap;
				overflow: hidden;
				text-overflow: ellipsis;
			}

			.readonly-day.active {
				background: var(--primary-color);
				border-color: var(--primary-color);
				color: var(--text-primary-color, white);
				opacity: 0.7;
			}

			.readonly-day.inactive {
				background: var(--secondary-background-color);
				color: var(--secondary-text-color);
				opacity: 0.75;
			}

			.readonly-indicator {
				display: inline-flex;
				align-items: center;
				gap: 4px;
				margin-left: auto;
				color: var(--secondary-text-color);
				font-size: 12px;
				white-space: nowrap;
			}

			.readonly-indicator ha-icon {
				--mdc-icon-size: 15px;
			}

			@media (max-width: 600px) {
				.weekdays {
					grid-template-columns: repeat(4, minmax(0, 1fr));
				}
			}
		`,
	];
}

if (!customElements.get('solark-time-of-use-enabled')) {
	customElements.define('solark-time-of-use-enabled', SolArkTimeOfUseEnabled);
}
