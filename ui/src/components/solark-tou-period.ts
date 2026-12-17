import { LitElement, html, css } from "lit";
import { live } from "lit/directives/live.js";
import { property } from "lit/decorators.js";

import { solarkStyles } from "../styles/solark.styles.js";

import type {
  SolArkLocalize,
  SolArkTranslationCategory,
} from "../translation.js";

import { solArkTranslate } from "../translation.js";

import {
  CHARGE_SELL_VALUES,
  type TouPeriod,
  type TouPeriodChange,
  type TouPeriodField,
} from "../types/tou.js";

import { formatTime, parseTime } from "../utils/time.js";

type TouTranslations = Partial<
  Record<SolArkTranslationCategory, SolArkLocalize>
>;

export class SolArkTouPeriod extends LitElement {
  @property({ attribute: false })
  public period!: TouPeriod;

  @property({ type: Number })
  public measureMode = 0;

  @property({ type: Boolean })
  public disabled = false;

  @property({ attribute: false })
  public translations: TouTranslations = {};

  private _t(
    category: SolArkTranslationCategory,
    key: string,
    fallback: string,
    values?: Record<string, string | number>,
  ): string {
    return solArkTranslate(
      this.translations[category],
      category,
      key,
      fallback,
      values,
    );
  }

  private _emitChange(
    field: TouPeriodField,
    value: number,
  ): void {
    const detail: TouPeriodChange = {
      period: this.period.period,
      field,
      value,
    };

    this.dispatchEvent(
      new CustomEvent<TouPeriodChange>("period-changed", {
        detail,
        bubbles: true,
        composed: true,
      }),
    );
  }

  private _setNumber(
    field: TouPeriodField,
    event: Event,
  ): void {
    const target = event.currentTarget as HTMLInputElement;
    const value = Number(target.value);

    if (target.value !== "" && Number.isFinite(value)) {
      this._emitChange(field, value);
    }
  }

  private _setTime(event: Event): void {
    const target = event.currentTarget as HTMLInputElement;
    const value = parseTime(target.value);

    if (value !== undefined) {
      this._emitChange("time", value);
    }
  }

  protected render() {
    if (!this.period) return html``;

    const period = this.period;

    return html`
            <section class="period">
                <h3>
                    ${this._t(
      "ui_panel",
      "solark_tou.period",
      "Period {period}",
      { period: period.period },
    )}
                </h3>

                <div class="fields">
                    <label>
                        ${this._t(
      "ui_panel",
      "solark_tou.starting_time",
      "Starting Time",
    )}
                        <input
                            class="form-control"
                            type="time"
                            .value=${formatTime(period.time)}
                            .disabled=${this.disabled}
                            @change=${(event: Event) => this._setTime(event)}
                        />
                    </label>

                    <label>
                        ${this._t(
      "ui_panel",
      "solark_tou.power",
      "Power (W)",
    )}
                        <input
                            class="form-control"
                            type="number"
                            min="0"
                            max="65535"
                            step="1"
                            .value=${String(period.power)}
                            .disabled=${this.disabled}
                            @change=${(event: Event) =>
        this._setNumber("power", event)}
                        />
                    </label>

                    ${this.measureMode === 0
        ? html`
                            <label>
                                ${this._t(
          "ui_panel",
          "solark_tou.voltage",
          "Voltage (V)",
        )}
                                <input
                                    class="form-control"
                                    type="number"
                                    min="0"
                                    max="6553.5"
                                    step="0.1"
                                    .value=${String(period.voltage)}
                                    .disabled=${this.disabled}
                                    @change=${(event: Event) =>
            this._setNumber("voltage", event)}
                                />
                            </label>
                        `
        : this.measureMode === 1
          ? html`
                                <label>
                                    ${this._t(
            "ui_panel",
            "solark_tou.soc",
            "SOC (%)",
          )}
                                    <input
                                        class="form-control"
                                        type="number"
                                        min="0"
                                        max="100"
                                        step="1"
                                        .value=${String(period.soc)}
                                        .disabled=${this.disabled}
                                        @change=${(event: Event) =>
              this._setNumber("soc", event)}
                                    />
                                </label>
                            `
          : ""}

                    <label>
                        ${this._t(
            "ui_panel",
            "solark_tou.charge_sell",
            "Charge / Sell",
          )}
                        <select
                            class="form-control"
                            .value=${live(String(period.charge_sell))}
                            .disabled=${this.disabled}
                            @change=${(event: Event) =>
        this._setNumber("charge_sell", event)}
                        >
                            ${CHARGE_SELL_VALUES.map(
          (value) => html`
                                    <option value=${String(value)}>
                                        ${this._t(
            "entity",
            `sensor.tou_charge_sell_values.state.${value}`,
            String(value),
          )}
                                    </option>
                                `,
        )}
                        </select>
                    </label>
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
        `,
  ];
}

if (!customElements.get("solark-tou-period")) {
  customElements.define("solark-tou-period", SolArkTouPeriod);
}