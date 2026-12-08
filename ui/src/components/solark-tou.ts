
import { LitElement, html, css } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";

interface TouPeriod {
    period: number;
    time: number;
    power: number;
    voltage: number;
    soc: number;
    charge_sell: number;
}

interface TouResponse {
    batt_measure_mode_raw: number;
    periods: TouPeriod[];
}

const CHARGE_SELL_OPTIONS = [
    { value: 0, label: "None" },
    { value: 1, label: "Charge" },
    { value: 2, label: "Sell" },
    { value: 3, label: "Charge & Sell" },
];

export class SolArkTou extends LitElement {
    @property({ attribute: false })
    public hass!: HomeAssistant;

    @property()
    public configEntryId!: string;

    @state()
    private _measureMode = 0;

    @state()
    private _periods: TouPeriod[] = [];

    @state()
    private _draft: TouPeriod[] = [];

    @state()
    private _loading = false;

    @state()
    private _saving = false;

    @state()
    private _error?: string;

    protected updated(changed: Map<string, unknown>) {
        if (
            (changed.has("hass") || changed.has("configEntryId")) &&
            this.hass &&
            this.configEntryId
        ) {
            void this._load();
        }
    }

    private async _load() {
        if (!this.hass || !this.configEntryId || this._loading) return;

        this._loading = true;
        this._error = undefined;

        try {
            const response = await this.hass.callWS<TouResponse>({
                type: "solark/get_tou",
                entry_id: this.configEntryId,
            });

            if (
                response.periods.length !== 6 ||
                response.periods.some(
                    (period, index) => period.period !== index + 1,
                )
            ) {
                throw new Error("The backend did not return six valid TOU periods.");
            }

            if (![0, 1].includes(response.batt_measure_mode_raw)) {
                throw new Error("Invalid battery measurement mode.");
            }

            this._measureMode = response.batt_measure_mode_raw;
            this._periods = response.periods.map((period) => ({ ...period }));
            this._draft = response.periods.map((period) => ({ ...period }));
        } catch (error) {
            this._error = `Could not load TOU settings: ${String(error)}`;
        } finally {
            this._loading = false;
        }
    }

    private _updatePeriod(
        periodIndex: number,
        field: keyof Omit<TouPeriod, "period">,
        value: number,
    ) {
        this._draft = this._draft.map((period) =>
            period.period === periodIndex
                ? { ...period, [field]: value }
                : period,
        );
        this._error = undefined;
    }

    private _setNumber(
        period: number,
        field: keyof Omit<TouPeriod, "period">,
        event: Event,
    ) {
        const target = event.currentTarget as HTMLInputElement;
        const value = Number(target.value);

        if (target.value !== "" && Number.isFinite(value)) {
            this._updatePeriod(period, field, value);
        }
    }

    private _setTime(period: number, event: Event) {
        const target = event.currentTarget as HTMLInputElement;
        const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(target.value);

        if (!match) return;

        const value = Number(match[1]) * 100 + Number(match[2]);
        this._updatePeriod(period, "time", value);
    }

    private _formatTime(value: number): string {
        const hours = Math.floor(value / 100);
        const minutes = value % 100;

        if (
            !Number.isInteger(value) ||
            hours > 23 ||
            minutes > 59 ||
            value < 0
        ) {
            return "";
        }

        return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
    }

    private _hasChanges(): boolean {
        return this._draft.some((period, index) => {
            const original = this._periods[index];

            return (
                !original ||
                period.time !== original.time ||
                period.power !== original.power ||
                period.voltage !== original.voltage ||
                period.soc !== original.soc ||
                period.charge_sell !== original.charge_sell
            );
        });
    }

    private async _save() {
        if (this._draft.length !== 6) return;

        this._saving = true;
        this._error = undefined;

        try {
            await this.hass.callWS({
                type: "solark/set_tou",
                entry_id: this.configEntryId,
                periods: this._draft.map((period) => ({ ...period })),
            });

            await this._load();
        } catch (error) {
            this._error = `Could not save TOU settings: ${String(error)}`;
        } finally {
            this._saving = false;
        }
    }

    private async _cancel() {
        await this._load();
    }

    private _chargeSellLabel(value: number): string {
        return (
            CHARGE_SELL_OPTIONS.find((option) => option.value === value)?.label ??
            "Unknown"
        );
    }

    protected render() {
        if (this._loading && !this._draft.length) {
            return html`<div class="message">Loading TOU settings…</div>`;
        }

        return html`
      <ha-card header="Time of Use Settings">
        <div class="content">
          <div class="mode">
            Battery measurement:
            <strong>
              ${this._measureMode === 0 ? "Voltage" : "SOC"}
            </strong>
          </div>

          ${this._draft.map(
            (period) => html`
              <section class="period">
                <h3>Period ${period.period}</h3>

                <div class="fields">
                  <label>
                    Starting Time
                    <input
                      type="time"
                      .value=${this._formatTime(period.time)}
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
                    this._setTime(period.period, event)}
                    />
                  </label>

                  <label>
                    Power (W)
                    <input
                      type="number"
                      min="0"
                      max="65535"
                      step="1"
                      .value=${String(period.power)}
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
                    this._setNumber(period.period, "power", event)}
                    />
                  </label>

                  ${this._measureMode === 0
                    ? html`
                        <label>
                          Voltage (V)
                          <input
                            type="number"
                            min="0"
                            max="6553.5"
                            step="0.1"
                            .value=${String(period.voltage)}
                            .disabled=${this._saving}
                            @change=${(event: Event) =>
                            this._setNumber(
                                period.period,
                                "voltage",
                                event,
                            )}
                          />
                        </label>
                      `
                    : html`
                        <label>
                          SOC (%)
                          <input
                            type="number"
                            min="0"
                            max="100"
                            step="1"
                            .value=${String(period.soc)}
                            .disabled=${this._saving}
                            @change=${(event: Event) =>
                            this._setNumber(period.period, "soc", event)}
                          />
                        </label>
                      `}

                  <label>
                    Charge / Sell
                    <select
                      .value=${String(period.charge_sell)}
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
                    this._updatePeriod(
                        period.period,
                        "charge_sell",
                        Number((event.currentTarget as HTMLSelectElement).value),
                    )}
                    >
                      ${CHARGE_SELL_OPTIONS.map(
                        (option) => html`
                          <option value=${option.value}>
                            ${option.label}
                          </option>
                        `,
                    )}
                    </select>
                  </label>
                </div>
              </section>
            `,
        )}

          ${this._error
                ? html`<div class="error">${this._error}</div>`
                : ""}

          <div class="actions">
            <ha-button
              .disabled=${this._saving || !this._hasChanges()}
              @click=${() => this._save()}
            >
              Save
            </ha-button>

            <ha-button
              .disabled=${this._saving}
              @click=${() => this._cancel()}
            >
              Cancel
            </ha-button>
          </div>
        </div>
      </ha-card>
    `;
    }

    static styles = css`
    ha-card {
      height: 100%;
    }

    .content {
      padding: 16px;
    }

    .mode {
      margin-bottom: 16px;
      color: var(--secondary-text-color);
    }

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

    input,
    select {
      box-sizing: border-box;
      width: 100%;
      min-height: 40px;
      padding: 8px;
      border: 1px solid var(--divider-color);
      border-radius: 4px;
      background: var(--card-background-color);
      color: var(--primary-text-color);
      font: inherit;
    }

    input:disabled,
    select:disabled {
      opacity: 0.6;
    }

    .actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      padding-top: 16px;
    }

    .error {
      color: var(--error-color);
      margin-top: 12px;
    }

    .message {
      padding: 24px;
    }
  `;
}

if (!customElements.get("solark-tou")) {
    customElements.define("solark-tou", SolArkTou);
}
