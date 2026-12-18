import { LitElement, html, css } from "lit";
import { property } from "lit/decorators.js";

import { solarkStyles } from "../styles/solark.styles.js";

import type {
  SolArkLocalize,
  SolArkTranslationCategory,
} from "../translation.js";

import { solArkTranslate } from "../translation.js";

import type { TimeOfUsePeriod } from "../types/time_of_use.js";

import { formatTime, parseTime } from "../utils/time.js";

type TimeOfUseTranslations = Partial<
  Record<SolArkTranslationCategory, SolArkLocalize>
>;

type TimeOfUsePeriodField = keyof Omit<TimeOfUsePeriod, "period">;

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

  @property({ attribute: false })
  public translations: TimeOfUseTranslations = {};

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
    field: TimeOfUsePeriodField,
    value: number,
  ): void {
    const detail: TimeOfUsePeriodChange = {
      period: this.period.period,
      field,
      value,
    };

    this.dispatchEvent(
      new CustomEvent<TimeOfUsePeriodChange>("period-changed", {
        detail,
        bubbles: true,
        composed: true,
      }),
    );
  }

  private _setNumber(
    field: TimeOfUsePeriodField,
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
      "solark_time_of_use.period",
      "Period {period}",
      { period: period.period },
    )}
                </h3>

                <div class="fields">
                    <label>
                        ${this._t(
      "ui_panel",
      "solark_time_of_use.starting_time",
      "Starting Time",
    )}
                        <input
                            class="form-control"
                            type="time"
                            .value=${formatTime(period.time)}
                            .disabled=${this.disabled}
                            @change=${this._setTime}
                        />
                    </label>

                    <label>
                        ${this._t(
      "ui_panel",
      "solark_time_of_use.power",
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
          "solark_time_of_use.voltage",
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
            "solark_time_of_use.soc",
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
            "solark_time_of_use.charge_sell",
            "Charge / Sell",
          )}
                      <select
                          class="form-control"
                          .disabled=${this.disabled}
                          @change=${(event: Event) =>
        this._setNumber("charge_sell", event)}
                      >
                          ${period.charge_sell === 3
        ? html`
                                    <option value="3" selected disabled>
                                        ${this._t(
          "entity",
          "sensor.time_of_use_charge_sell_values.state.3",
          "Charge & Sell",
        )}
                                    </option>
                                `
        : ""}

                          ${CHARGE_SELL_VALUES.map(
          (value) => html`
                                  <option
                                      value=${String(value)}
                                      ?selected=${period.charge_sell === value}
                                  >
                                      ${this._t(
            "entity",
            `sensor.time_of_use_charge_sell_values.state.${value}`,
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

if (!customElements.get("solark-time-of-use-period")) {
  customElements.define("solark-time-of-use-period", SolArkTimeOfUsePeriod);
}