import { LitElement, html, css } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

import {
  solArkTranslate,
  type SolArkLocalize,
  type SolArkTranslationCategory,
} from "../translation.js";

interface TouPeriod {
  period: number;
  time: number;
  power: number;
  voltage: number;
  soc: number;
  charge_sell: number;
}

interface TouSettings {
  enabled: boolean;
  battery_measurement_mode: number;
  periods: TouPeriod[];
}

interface TouResponse {
  periods: TouPeriod[];
  enabled: boolean;
  battery_measurement_mode: number;
  current: TouSettings;
  draft: TouSettings;
  is_dirty: boolean;
  is_saving: boolean;
}

const CHARGE_SELL_VALUES = [0, 1, 2, 3] as const;
const BATTERY_MEASUREMENT_MODES = [0, 1, 2] as const;

const LOAD_RETRY_COUNT = 3;
const LOAD_RETRY_DELAY = 500;

let nextInstanceId = 0;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isTouPeriod(value: unknown): value is TouPeriod {
  if (!isRecord(value)) return false;

  return (
    typeof value.period === "number" &&
    Number.isInteger(value.period) &&
    typeof value.time === "number" &&
    Number.isFinite(value.time) &&
    typeof value.power === "number" &&
    Number.isFinite(value.power) &&
    typeof value.voltage === "number" &&
    Number.isFinite(value.voltage) &&
    typeof value.soc === "number" &&
    Number.isFinite(value.soc) &&
    typeof value.charge_sell === "number" &&
    Number.isInteger(value.charge_sell) &&
    CHARGE_SELL_VALUES.some((valid) => valid === value.charge_sell)
  );
}

function isTouPeriods(value: unknown): value is TouPeriod[] {
  return (
    Array.isArray(value) &&
    value.length === 6 &&
    value.every(
      (period, index) =>
        isTouPeriod(period) && period.period === index + 1,
    )
  );
}

function isTouSettings(value: unknown): value is TouSettings {
  if (!isRecord(value)) return false;

  return (
    typeof value.enabled === "boolean" &&
    typeof value.battery_measurement_mode === "number" &&
    BATTERY_MEASUREMENT_MODES.some(
      (validMode) => validMode === value.battery_measurement_mode,
    ) &&
    isTouPeriods(value.periods)
  );
}

function isTouResponse(value: unknown): value is TouResponse {
  if (!isRecord(value)) return false;

  return (
    typeof value.enabled === "boolean" &&
    typeof value.battery_measurement_mode === "number" &&
    BATTERY_MEASUREMENT_MODES.some(
      (validMode) => validMode === value.battery_measurement_mode,
    ) &&
    isTouPeriods(value.periods) &&
    isTouSettings(value.current) &&
    isTouSettings(value.draft) &&
    typeof value.is_dirty === "boolean" &&
    typeof value.is_saving === "boolean"
  );
}

export class SolArkTou extends LitElement {
  private readonly _instanceId = ++nextInstanceId;

  @state()
  private _translations: Partial<
    Record<SolArkTranslationCategory, SolArkLocalize>
  > = {};

  private _translationLanguage?: string;

  private _requestedConfigEntryId?: string;

  private _loadingRequest = false;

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

  @state()
  private _diagnostics = "";

  @state()
  private _rawResponse: unknown = null;

  protected updated(changed: Map<string, unknown>): void {
    if (
      this.hass &&
      this.configEntryId &&
      changed.has("configEntryId")
    ) {
      void this._load();
    } else if (
      this.hass &&
      this.configEntryId &&
      !this._requestedConfigEntryId &&
      !this._loadingRequest
    ) {
      void this._load();
    }

    if (
      changed.has("hass") &&
      this.hass &&
      this._translationLanguage !== this.hass.language
    ) {
      void this._loadTranslations();
    }
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();

    console.debug(
      `[SolArk TOU #${this._instanceId}] Disconnected.`,
    );
  }

  private async _loadTranslations(): Promise<void> {
    if (!this.hass) return;

    const hass = this.hass;
    const language = hass.language;

    try {
      const [uiPanel, entity] = await Promise.all([
        hass.loadBackendTranslation("ui_panel", "solark"),
        hass.loadBackendTranslation("entity", "solark"),
      ]);

      if (this.hass?.language !== language) return;

      this._translations = {
        ui_panel: uiPanel,
        entity,
      };

      this._translationLanguage = language;
    } catch (error) {
      console.error(
        "[SolArk TOU] Could not load translations:",
        error,
      );
    }
  }

  private _t(
    category: SolArkTranslationCategory,
    key: string,
    fallback: string,
    values?: Record<string, string | number>,
  ): string {
    return solArkTranslate(
      this._translations[category],
      category,
      key,
      fallback,
      values,
    );
  }

  private async _load(force = false): Promise<void> {
    if (
      !this.hass ||
      !this.configEntryId ||
      this._loadingRequest
    ) {
      return;
    }

    const hass = this.hass;
    const configEntryId = this.configEntryId;

    if (
      !force &&
      this._requestedConfigEntryId === configEntryId
    ) {
      return;
    }

    this._loadingRequest = true;
    this._loading = true;
    this._error = undefined;

    this._diagnostics = JSON.stringify(
      {
        instanceId: this._instanceId,
        configEntryId,
        status: "Loading",
        attempts: 0,
      },
      null,
      2,
    );

    let successful = false;

    try {
      for (
        let attempt = 1;
        attempt <= LOAD_RETRY_COUNT;
        attempt++
      ) {
        if (
          this.configEntryId !== configEntryId ||
          !this.isConnected
        ) {
          return;
        }

        try {
          const response: unknown = await hass.callWS({
            type: "solark/get_tou",
            entry_id: configEntryId,
          });

          if (this.configEntryId !== configEntryId) return;

          this._rawResponse = response;

          this._diagnostics = JSON.stringify(
            {
              instanceId: this._instanceId,
              configEntryId,
              attempt,
              responseType: typeof response,
              response,
            },
            null,
            2,
          );

          if (!isTouResponse(response)) {
            if (attempt < LOAD_RETRY_COUNT) {
              this._diagnostics = JSON.stringify(
                {
                  instanceId: this._instanceId,
                  configEntryId,
                  attempt,
                  status: "Incomplete response; retrying",
                  response,
                },
                null,
                2,
              );

              await new Promise((resolve) =>
                window.setTimeout(resolve, LOAD_RETRY_DELAY),
              );

              continue;
            }

            throw new Error(
              "The backend returned incomplete or invalid TOU settings after multiple attempts.",
            );
          }

          this._measureMode =
            response.draft.battery_measurement_mode;

          this._periods = response.current.periods.map(
            (period) => ({ ...period }),
          );

          this._draft = response.draft.periods.map(
            (period) => ({ ...period }),
          );

          this._requestedConfigEntryId = configEntryId;

          this._diagnostics = JSON.stringify(
            {
              instanceId: this._instanceId,
              configEntryId,
              status: "Loaded",
              attempt,
              enabled: response.current.enabled,
              battery_measurement_mode:
                response.current.battery_measurement_mode,
              is_dirty: response.is_dirty,
              is_saving: response.is_saving,
              current_periods: response.current.periods,
              draft_periods: response.draft.periods,
            },
            null,
            2,
          );

          successful = true;

          break;
        } catch (error) {
          if (this.configEntryId !== configEntryId) return;

          if (attempt === LOAD_RETRY_COUNT) {
            throw error;
          }

          this._diagnostics = JSON.stringify(
            {
              instanceId: this._instanceId,
              configEntryId,
              attempt,
              status: "WebSocket request failed; retrying",
              error: String(error),
            },
            null,
            2,
          );

          await new Promise((resolve) =>
            window.setTimeout(resolve, LOAD_RETRY_DELAY),
          );
        }
      }

      if (!successful) {
        throw new Error("Unable to load TOU settings.");
      }

      console.debug(
        `[SolArk TOU #${this._instanceId}] Loaded configuration ${configEntryId}.`,
      );
    } catch (error) {
      if (this.configEntryId !== configEntryId) return;

      this._error = this._t(
        "ui_panel",
        "solark_tou.load_error",
        "Could not load TOU settings: {error}",
        { error: String(error) },
      );

      this._diagnostics = JSON.stringify(
        {
          instanceId: this._instanceId,
          configEntryId,
          status: "Load failed",
          error: String(error),
          response: this._rawResponse,
        },
        null,
        2,
      );

      console.error(
        `[SolArk TOU #${this._instanceId}] Load failed:`,
        error,
      );
    } finally {
      this._loadingRequest = false;
      this._loading = false;

      if (
        this.isConnected &&
        this.hass &&
        this.configEntryId &&
        this.configEntryId !== configEntryId
      ) {
        void this._load();
      }
    }
  }

  private _updatePeriod(
    periodIndex: number,
    field: keyof Omit<TouPeriod, "period">,
    value: number,
  ): void {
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
  ): void {
    const target = event.currentTarget as HTMLInputElement;
    const value = Number(target.value);

    if (target.value !== "" && Number.isFinite(value)) {
      this._updatePeriod(period, field, value);
    }
  }

  private _setTime(period: number, event: Event): void {
    const target = event.currentTarget as HTMLInputElement;

    const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(
      target.value,
    );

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

  private async _save(): Promise<void> {
    if (
      !this.hass ||
      !this.configEntryId ||
      this._draft.length !== 6 ||
      this._saving ||
      this._loading
    ) {
      return;
    }

    const configEntryId = this.configEntryId;

    this._saving = true;
    this._error = undefined;

    try {
      await this.hass.callWS({
        type: "solark/set_tou",
        entry_id: configEntryId,
        periods: this._draft.map((period) => ({
          ...period,
        })),
      });

      if (this.configEntryId !== configEntryId) return;

      await this._load(true);
    } catch (error) {
      this._error = this._t(
        "ui_panel",
        "solark_tou.save_error",
        "Could not save TOU settings: {error}",
        { error: String(error) },
      );

      console.error(
        `[SolArk TOU #${this._instanceId}] Save failed:`,
        error,
      );
    } finally {
      this._saving = false;
    }
  }

  private async _cancel(): Promise<void> {
    if (this._saving || this._loading) return;

    await this._load(true);
  }

  protected render() {
    if (this._loading && !this._draft.length) {
      return html`
        <div class="message">
          ${this._t(
        "ui_panel",
        "solark_tou.loading",
        "Loading TOU settings…",
      )}
        </div>
      `;
    }

    return html`
      <ha-card
        header=${this._t(
      "ui_panel",
      "solark_tou.title",
      "Time of Use Settings",
    )}
      >
        <div class="content">
          <div class="mode">
            ${this._t(
      "ui_panel",
      "solark_tou.battery_measurement",
      "Battery measurement:",
    )}
            <strong>
              ${this._t(
      "entity",
      `sensor.battery_measurement_mode_values.state.${this._measureMode}`,
      String(this._measureMode),
    )}
            </strong>
          </div>

          ${this._draft.map(
      (period) => html`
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
                      type="time"
                      .value=${this._formatTime(period.time)}
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
          this._setTime(period.period, event)}
                    />
                  </label>

                  <label>
                    ${this._t(
            "ui_panel",
            "solark_tou.power",
            "Power (W)",
          )}
                    <input
                      type="number"
                      min="0"
                      max="65535"
                      step="1"
                      .value=${String(period.power)}
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
          this._setNumber(
            period.period,
            "power",
            event,
          )}
                    />
                  </label>

                  ${this._measureMode === 0
          ? html`
                        <label>
                          ${this._t(
            "ui_panel",
            "solark_tou.voltage",
            "Voltage (V)",
          )}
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
          : this._measureMode === 1
            ? html`
                          <label>
                            ${this._t(
              "ui_panel",
              "solark_tou.soc",
              "SOC (%)",
            )}
                            <input
                              type="number"
                              min="0"
                              max="100"
                              step="1"
                              .value=${String(period.soc)}
                              .disabled=${this._saving}
                              @change=${(event: Event) =>
                this._setNumber(
                  period.period,
                  "soc",
                  event,
                )}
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
                      .disabled=${this._saving}
                      @change=${(event: Event) =>
          this._updatePeriod(
            period.period,
            "charge_sell",
            Number(
              (event.currentTarget as HTMLSelectElement).value,
            ),
          )}
                    >
                      ${CHARGE_SELL_VALUES.map(
            (value) => html`
                          <option
                            value=${value}
                            .selected=${value === period.charge_sell}
                          >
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
            `,
    )}

          ${this._error
        ? html`
                <div class="error">
                  ${this._error}
                  <ha-button
                    .disabled=${this._loading || this._saving}
                    @click=${() => this._load(true)}
                  >
                    ${this._t(
          "ui_panel",
          "solark_tou.retry",
          "Retry",
        )}
                  </ha-button>
                </div>
              `
        : ""}

          <div class="actions">
            <ha-button
              .disabled=${this._saving || this._loading || !this._hasChanges()}
              @click=${() => this._save()}
            >
              ${this.hass.localize("ui.common.save")}
            </ha-button>

            <ha-button
              .disabled=${this._saving || this._loading}
              @click=${() => this._cancel()}
            >
              ${this.hass.localize("ui.common.cancel")}
            </ha-button>
          </div>

          <details>
            <summary>
              ${this._t(
          "ui_panel",
          "solark_tou.diagnostics",
          "TOU Diagnostics",
        )}
            </summary>

            <div class="diagnostics">
              <pre>
                ${this._diagnostics ||
      this._t(
        "ui_panel",
        "solark_tou.no_response",
        "No response received yet.",
      )}
              </pre>
            </div>
          </details>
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
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      color: var(--error-color);
      margin-top: 12px;
    }

    .message {
      padding: 24px;
    }

    details {
      margin-top: 20px;
      border-top: 1px solid var(--divider-color);
      padding-top: 12px;
    }

    summary {
      cursor: pointer;
      color: var(--primary-text-color);
      font-weight: 500;
    }

    .diagnostics {
      margin-top: 12px;
      padding: 12px;
      overflow-x: auto;
      background: var(--secondary-background-color);
      border-radius: 4px;
    }

    .diagnostics pre {
      margin: 0;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      font-size: 12px;
      color: var(--primary-text-color);
    }
  `;
}

if (!customElements.get("solark-tou")) {
  customElements.define("solark-tou", SolArkTou);
}