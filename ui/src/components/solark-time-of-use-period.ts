import { LitElement, html, css } from 'lit';
import { property } from 'lit/decorators.js';

import { solarkStyles } from '../styles/solark.styles.js';

import type { SolArkLocalize, SolArkTranslationCategory } from '../translation.js';

import { solArkTranslate } from '../translation.js';

import type { TimeOfUsePeriod } from '../types/time_of_use.js';

import { formatTime, parseTime } from '../utils/time.js';

type TimeOfUseTranslations = Partial<Record<SolArkTranslationCategory, SolArkLocalize>>;

type TimeOfUsePeriodField = keyof Omit<TimeOfUsePeriod, 'period'>;

export interface TimeOfUsePeriodChange {
	period: number;
	field: TimeOfUsePeriodField;
	value: number;
}

// Only these values are available for editing.
// Existing inverter value of 3 remains readable.
const CHARGE_SELL_VALUES = [0, 1, 2] as const;

export class SolArkTimeOfUsePeriod extends LitElement {
	@property({ attribute: false })
	public period!: TimeOfUsePeriod;

	@property({ type: Number })
	public measureMode = 0;

	@property({ type: Boolean })
	public disabled = false;

	@property({ type: Boolean, attribute: 'read-only' })
	public readOnly = false;

	@property({ attribute: false })
	public translations: TimeOfUseTranslations = {};

	private _t(
		category: SolArkTranslationCategory,
		key: string,
		fallback: string,
		values?: Record<string, string | number>,
	): string {
		return solArkTranslate(this.translations[category], category, key, fallback, values);
	}

	private _emitChange(field: TimeOfUsePeriodField, value: number): void {
		if (this.disabled || this.readOnly) return;

		const detail: TimeOfUsePeriodChange = {
			period: this.period.period,
			field,
			value,
		};

		this.dispatchEvent(
			new CustomEvent<TimeOfUsePeriodChange>('period-changed', {
				detail,
				bubbles: true,
				composed: true,
			}),
		);
	}

	private _setNumber(field: TimeOfUsePeriodField, event: Event): void {
		const target = event.currentTarget as HTMLInputElement;
		const value = Number(target.value);

		if (target.value !== '' && Number.isFinite(value)) {
			this._emitChange(field, value);
		}
	}

	private _setTime(event: Event): void {
		const target = event.currentTarget as HTMLInputElement;
		const value = parseTime(target.value);

		if (value !== undefined) {
			this._emitChange('time', value);
		}
	}

	private _formatDisplayTime(value: number): string {
		const time = formatTime(value);
		if (!time) return '';

		const [hours, minutes] = time.split(':').map(Number);
		const date = new Date(2000, 0, 1, hours, minutes);

		return new Intl.DateTimeFormat(undefined, {
			hour: 'numeric',
			minute: '2-digit',
		}).format(date);
	}

	private _renderValue(value: string): ReturnType<typeof html> {
		return html`<div class="readonly-value">${value}</div>`;
	}

	private _renderNumberField(
		label: string,
		value: number,
		field: TimeOfUsePeriodField,
		min: number,
		max: number,
		step: number,
	): ReturnType<typeof html> {
		return html`
			<label>
				${label}
				${this.readOnly
					? this._renderValue(String(value))
					: html`
							<input
								class="form-control"
								type="number"
								min=${min}
								max=${max}
								step=${step}
								.value=${String(value)}
								.disabled=${this.disabled}
								@change=${(event: Event) => this._setNumber(field, event)}
							/>
						`}
			</label>
		`;
	}

	private _renderChargeSell(): ReturnType<typeof html> {
		const currentValue = this._t(
			'entity',
			`sensor.time_of_use_charge_sell_values.state.${this.period.charge_sell}`,
			String(this.period.charge_sell),
		);

		return html`
			<label>
				${this._t('ui_panel', 'solark_time_of_use.charge_sell', 'Charge / Sell')}
				${this.readOnly
					? this._renderValue(currentValue)
					: html`
							<select
								class="form-control"
								.disabled=${this.disabled}
								.value=${String(this.period.charge_sell)}
								@change=${(event: Event) => this._setNumber('charge_sell', event)}
							>
								${this.period.charge_sell === 3
									? html` <option value="3" disabled>${currentValue}</option> `
									: ''}
								${CHARGE_SELL_VALUES.map(
									(value) => html`
										<option value=${String(value)}>
											${this._t(
												'entity',
												`sensor.time_of_use_charge_sell_values.state.${value}`,
												String(value),
											)}
										</option>
									`,
								)}
							</select>
						`}
			</label>
		`;
	}

	protected render() {
		if (!this.period) return html``;

		const period = this.period;

		return html`
			<section class="period" ?data-read-only=${this.readOnly}>
				<h3>
					${this._t('ui_panel', 'solark_time_of_use.period', 'Period {period}', {
						period: period.period,
					})}
				</h3>

				<div class="fields">
					<label>
						${this._t('ui_panel', 'solark_time_of_use.starting_time', 'Starting Time')}
						${this.readOnly
							? this._renderValue(this._formatDisplayTime(period.time))
							: html`
									<input
										class="form-control"
										type="time"
										.value=${formatTime(period.time)}
										.disabled=${this.disabled}
										@change=${this._setTime}
									/>
								`}
					</label>

					${this._renderNumberField(
						this._t('ui_panel', 'solark_time_of_use.power', 'Power (W)'),
						period.power,
						'power',
						0,
						65535,
						1,
					)}
					${this.measureMode === 0
						? this._renderNumberField(
								this._t('ui_panel', 'solark_time_of_use.voltage', 'Voltage (V)'),
								period.voltage,
								'voltage',
								0,
								6553.5,
								0.1,
							)
						: this.measureMode === 1
							? this._renderNumberField(
									this._t('ui_panel', 'solark_time_of_use.soc', 'SOC (%)'),
									period.soc,
									'soc',
									0,
									100,
									1,
								)
							: ''}
					${this._renderChargeSell()}
				</div>
			</section>
		`;
	}

	static styles = [
		solarkStyles,
		css`
			.period {
				padding: 12px 0;
				border-bottom: 1px solid var(--divider-color);
			}

			h3 {
				margin: 0 0 12px;
				color: var(--primary-text-color);
				font-size: 16px;
			}

			.fields {
				display: grid;
				grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
				gap: 12px;
			}

			label {
				display: flex;
				flex-direction: column;
				gap: 6px;
				font-size: 13px;
				color: var(--secondary-text-color);
			}

			.readonly-value {
				display: flex;
				align-items: center;
				min-height: 40px;
				box-sizing: border-box;
				padding: 0 12px;
				border: 1px solid var(--divider-color);
				border-radius: var(--ha-control-border-radius, 8px);
				background: var(--secondary-background-color);
				color: var(--primary-text-color);
				font-size: var(--ha-font-size-m);
				cursor: default;
			}

			.period[data-read-only] .readonly-value {
				border-style: dashed;
			}
		`,
	];
}

if (!customElements.get('solark-time-of-use-period')) {
	customElements.define('solark-time-of-use-period', SolArkTimeOfUsePeriod);
}
