
import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

interface SolArkOptionsData {
  read_time_of_use_registers: boolean;
  enable_register_writes: boolean;
  extended_data_metrics: boolean;
  max_registers_per_read: number;
}

@customElement("solark-options")
export class SolArkOptions extends LitElement {
  @property({ attribute: false })
  public hass!: HomeAssistant;

  @property()
  public configEntryId!: string;

  @property({ attribute: false })
  public options!: SolArkOptionsData;

  @state()
  private _draft!: SolArkOptionsData;

  @state()
  private _saving = false;

  @state()
  private _error?: string;

  protected willUpdate(changed: Map<string, unknown>) {
    if (changed.has("options") && this.options) {
      this._draft = { ...this.options };
    }
  }

  private _setBoolean(
    key: keyof SolArkOptionsData,
    event: Event,
  ) {
    const target = event.currentTarget as HTMLInputElement;

    this._draft = {


      ...this._draft,
      [key]: target.checked,
    };
  }

  private _setNumber(event: Event) {
    const target = event.currentTarget as HTMLInputElement;

    this._draft = {
      ...this._draft,
      max_registers_per_read: Number(target.value),
    };
  }

  private async _save() {
    this._saving = true;
    this._error = undefined;

    try {
      const flow = await this.hass.callApi<any>(
        "POST",
        "config/config_entries/options/flow",
        { handler: this.configEntryId },
      );

      await this.hass.callApi(
        "POST",
        `config/config_entries/options/flow/${flow.flow_id}`,
        this._draft,
      );

      this.options = await this.hass.callWS<SolArkOptionsData>({
        type: "solark/get_options",
        entry_id: this.configEntryId,
      });
      this.dispatchEvent(
        new CustomEvent<SolArkOptionsData>("options-saved", {
          detail: this.options,
          bubbles: true,
          composed: true,
        }),
      );
    } catch (err) {
      this._error = String(err);
    } finally {
      this._saving = false;
    }
  }

  protected render() {
    return html`
      <ha-card header="SolArk Configuration">
        <div class="content">
          <div class="option">
            <div class="description">
              <div class="name">Read time-of-use registers</div>
              <div class="secondary">
                Enable collection of TOU register data.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.read_time_of_use_registers ?? false}
              @change=${(ev: Event) =>
                this._setBoolean("read_time_of_use_registers", ev)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Enable register writes</div>
              <div class="secondary">
                Allow writing supported inverter registers.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.enable_register_writes ?? false}
              @change=${(ev: Event) =>
                this._setBoolean("enable_register_writes", ev)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Extended data metrics</div>
              <div class="secondary">
                Collect additional inverter metrics.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.extended_data_metrics ?? false}
              @change=${(ev: Event) =>
                this._setBoolean("extended_data_metrics", ev)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Maximum registers per read</div>
              <div class="secondary">
                Maximum number of contiguous Modbus registers.
              </div>
            </div>

            <ha-input
              type="number"
              min="1"
              max="125"
              .value=${String(
                this._draft?.max_registers_per_read ?? 100
              )}
              @change=${this._setNumber}
            ></ha-input>
          </div>

          ${this._error
            ? html`<div class="error">${this._error}</div>`
            : ""}

          <ha-button
            @click=${this._save}
            .disabled=${this._saving}
          >
            Save
          </ha-button>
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

    .option {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 0;
      border-bottom: 1px solid var(--divider-color);
    }

    .description {
      flex: 1;
    }

    .name {
      font-weight: 500;
      color: var(--primary-text-color);
    }

    .secondary {
      font-size: 12px;
      color: var(--secondary-text-color);
      margin-top: 4px;
    }

    ha-input {
      width: 100px;
    }

    ha-button {
      margin-top: 20px;
    }

    .error {
      color: var(--error-color);
      margin-top: 12px;
    }
  `;
}
