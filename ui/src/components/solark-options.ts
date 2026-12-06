
import { LitElement, css, html } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

interface SolArkOptionsData {
  read_time_of_use_registers: boolean;
  enable_register_writes: boolean;
  enable_extended_data_metrics: boolean;
  max_registers_per_read: number;
}

type SolArkOptionKey = keyof SolArkOptionsData;
type SolArkOptionEntityIds = Record<SolArkOptionKey, string | null>;

export class SolArkOptions extends LitElement {
  @property({ attribute: false })
  public hass!: HomeAssistant;

  @property({ attribute: false })
  public options!: SolArkOptionsData;

  @property()
  public configEntryId!: string;

  @property({ attribute: false })
  public entityIds!: SolArkOptionEntityIds;

  @state()
  private _saving = false;

  @state()
  private _draft?: SolArkOptionsData;

  @state()
  private _error?: string;

  protected willUpdate(changed: Map<string, unknown>) {
    if (changed.has("options") && this.options) {
      this._draft = { ...this.options };
    }
  }

  private _setBoolean(key: SolArkOptionKey, event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    this._setOption(key, target.checked);
  }

  private _setNumber(event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    const value = Number(target.value);
    if (Number.isFinite(value)) {
      this._setOption("max_registers_per_read", value);
    }
  }

  private _setOption(key: SolArkOptionKey, value: boolean | number) {
    this._draft = { ...(this._draft ?? this.options), [key]: value };
    this._error = undefined;
  }

  private _hasChanges(): boolean {
    if (!this._draft || !this.options) return false;
    return (Object.keys(this.options) as SolArkOptionKey[]).some(
      (key) => this._draft?.[key] !== this.options[key],
    );
  }

  private async _save() {
    const original = this.options;
    const draft = this._draft ?? original;
    const changedKeys = (Object.keys(original) as SolArkOptionKey[]).filter(
      (key) => draft[key] !== original[key],
    );

    if (!changedKeys.length) return;

    const missingEntity = changedKeys.find((key) => !this.entityIds?.[key]);
    if (missingEntity) {
      this._error = `The entity for ${missingEntity} is not available.`;
      return;
    }

    const maxRegisters = draft.max_registers_per_read;
    if (!Number.isInteger(maxRegisters) || maxRegisters < 1 || maxRegisters > 125) {
      this._error = "Maximum registers per read must be between 1 and 125.";
      return;
    }

    this._saving = true;
    this._error = undefined;

    try {
      for (const key of changedKeys) {
        const entityId = this.entityIds[key]!;
        const value = draft[key];
        if (key === "max_registers_per_read") {
          await this.hass.callService("number", "set_value", {
            entity_id: entityId,
            value,
          });
        } else {
          await this.hass.callService(
            "switch",
            value ? "turn_on" : "turn_off",
            { entity_id: entityId },
          );
        }
      }

      await this._refreshOptions();
    } catch (err) {
      this._error = String(err);
      // Some earlier services may already have succeeded. Reflect the values
      // that are actually saved by the backend before allowing another edit.
      await this._refreshOptions();
    } finally {
      this._saving = false;
    }
  }

  private async _cancel() {
    this._saving = true;
    this._error = undefined;
    try {
      await this._refreshOptions();
    } catch (err) {
      this._error = `Could not reload saved options: ${String(err)}`;
    } finally {
      this._saving = false;
    }
  }

  private async _refreshOptions() {
    const options = await this.hass.callWS<SolArkOptionsData>({
      type: "solark/get_options",
      entry_id: this.configEntryId,
    });
    this.options = options;
    this._draft = { ...options };
    this.dispatchEvent(
      new CustomEvent<SolArkOptionsData>("options-updated", {
        detail: options,
        bubbles: true,
        composed: true,
      }),
    );
  }

  private _optionValue(key: SolArkOptionKey): boolean | number | undefined {
    return this._draft?.[key] ?? this.options?.[key];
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
              .checked=${this._optionValue("read_time_of_use_registers") ?? false}
              .disabled=${this._saving}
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
              .checked=${this._optionValue("enable_register_writes") ?? false}
              .disabled=${this._saving}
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
              .checked=${this._optionValue("enable_extended_data_metrics") ?? false}
              .disabled=${this._saving}
              @change=${(ev: Event) =>
                this._setBoolean("enable_extended_data_metrics", ev)}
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
                this._optionValue("max_registers_per_read") ?? 100
              )}
              .disabled=${this._saving}
              @change=${this._setNumber}
            ></ha-input>
          </div>

          ${this._error
            ? html`<div class="error">${this._error}</div>`
            : ""}

          <div class="actions">
            <ha-button
              .disabled=${this._saving || !this._hasChanges()}
              @click=${() => this._save()}
            >Save</ha-button>
            <ha-button
              .disabled=${this._saving}
              @click=${() => this._cancel()}
            >Cancel</ha-button>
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
  `;
}

if (!customElements.get("solark-options")) {
  customElements.define("solark-options", SolArkOptions);
}
