import { LitElement, html } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

import {
  solArkTranslate,
  type SolArkLocalize,
  type SolArkTranslationCategory,
} from "../translation.js";

import {
  getTouSettings,
  isTouResponse,
  setTouSettings,
} from "../api/tou.js";

import type {
  TouPeriod,
  TouPeriodChange,
} from "../types/tou.js";

import { solarkStyles } from "../styles/solark.styles.js";
import { solArkTouStyles } from "../styles/solark-tou.styles.js";

import "./solark-tou-period.js";
import "./solark-tou-diagnostics.js";

const LOAD_RETRY_COUNT = 3;
const LOAD_RETRY_DELAY = 500;

let nextInstanceId = 0;

type TouTranslations = Partial<
  Record<SolArkTranslationCategory, SolArkLocalize>
>;

export class SolArkTou extends LitElement {
  private readonly _instanceId = ++nextInstanceId;

  @state()
  private _translations: TouTranslations = {};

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

      const testKey =
        "component.solark.entity.sensor.tou_charge_sell_values.state.1";

      console.debug("[SolArk TOU] Entity translation test:", {
        language,
        entityTranslationLoaded: typeof entity,
        key: testKey,
        result: entity(testKey),
        chargeSellKeys: [0, 1, 2, 3].map((value) => ({
          value,
          result: entity(
            `component.solark.entity.sensor.tou_charge_sell_values.state.${value}`,
          ),
        })),
      });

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
          const response = await getTouSettings(
            hass,
            configEntryId,
          );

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

  private _handlePeriodChanged(
    event: CustomEvent<TouPeriodChange>,
  ): void {
    const { period, field, value } = event.detail;

    this._updatePeriod(period, field, value);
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
      await setTouSettings(
        this.hass,
        configEntryId,
        this._draft,
      );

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
              <solark-tou-period
                .period=${period}
                .measureMode=${this._measureMode}
                .disabled=${this._saving}
                .translations=${this._translations}
                @period-changed=${(
        event: CustomEvent<TouPeriodChange>,
      ) => this._handlePeriodChanged(event)}
              ></solark-tou-period>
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

          <solark-tou-diagnostics
            .title=${this._t(
          "ui_panel",
          "solark_tou.diagnostics",
          "TOU Diagnostics",
        )}
            .emptyMessage=${this._t(
          "ui_panel",
          "solark_tou.no_response",
          "No response received yet.",
        )}
            .content=${this._diagnostics}
          ></solark-tou-diagnostics>
        </div>
      </ha-card>
    `;
  }

  static styles = [solarkStyles, solArkTouStyles];
}

if (!customElements.get("solark-tou")) {
  customElements.define("solark-tou", SolArkTou);
}