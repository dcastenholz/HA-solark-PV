import { LitElement, css, html } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";
import { solarkStyles } from "../styles/solark.styles.js";

import type {
  OptionDefinition,
  OptionsData,
  OptionsResponse,
  OptionValue,
} from "../option-types.js";

type SolArkLocalize = Awaited<
  ReturnType<HomeAssistant["loadBackendTranslation"]>
>;

export class SolArkOptions extends LitElement {
  @property({ attribute: false })
  public hass!: HomeAssistant;

  @property({ attribute: false })
  public options!: OptionsData;

  @property({ attribute: false })
  public definitions!: OptionDefinition[];

  @property()
  public configEntryId!: string;

  @property({ attribute: false })
  public entityIds!: Record<string, string | null>;

  @state()
  private _saving = false;

  @state()
  private _draft?: OptionsData;

  @state()
  private _error?: string;

  @state()
  private _localize?: SolArkLocalize;

  protected willUpdate(changed: Map<string, unknown>) {
    if (changed.has("options") && this.options) {
      this._draft = { ...this.options };
    }
  }

  protected async firstUpdated() {
    await this._loadTranslations();
  }

  private async _loadTranslations() {
    try {
      this._localize = await this.hass.loadBackendTranslation(
        "options",
        "solark",
      );
    } catch (err) {
      console.error("SolArk: Could not load option translations.", err);
    }
  }

  private _label(definition: OptionDefinition): string {
    const key = `component.solark.options.step.init.data.${definition.key}`;
    const translated = this._localize?.(key);

    return translated && translated !== key
      ? translated
      : definition.key;
  }

  private _description(definition: OptionDefinition): string {
    const key = `component.solark.options.step.init.data_description.${definition.key}`;
    const translated = this._localize?.(key);

    return translated && translated !== key ? translated : "";
  }

  private _setBoolean(key: string, event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    this._setOption(key, target.checked);
  }

  private _setNumber(key: string, event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    const value = Number(target.value);
    if (Number.isFinite(value)) this._setOption(key, value);
  }

  private _setOption(key: string, value: OptionValue) {
    this._draft = { ...(this._draft ?? this.options), [key]: value };
    this._error = undefined;
  }

  private _hasChanges(): boolean {
    if (!this._draft || !this.options) return false;

    return this.definitions.some(
      ({ key }) => this._draft?.[key] !== this.options[key],
    );
  }

  private async _save() {
    const original = this.options;
    const draft = this._draft ?? original;

    const changedDefinitions = this.definitions.filter(
      ({ key }) => draft[key] !== original[key],
    );

    if (!changedDefinitions.length) return;

    const missingEntity = changedDefinitions.find(
      ({ key }) => !this.entityIds?.[key],
    );

    if (missingEntity) {
      this._error = `The entity for ${missingEntity.key} is not available.`;
      return;
    }

    for (const definition of changedDefinitions) {
      const value = draft[definition.key];

      if (
        definition.type === "number" &&
        (typeof value !== "number" ||
          !Number.isInteger(value) ||
          (definition.min !== undefined && value < definition.min) ||
          (definition.max !== undefined && value > definition.max))
      ) {
        this._error =
          `${this._label(definition)} must be between ${definition.min} and ${definition.max}.`;
        return;
      }
    }

    this._saving = true;
    this._error = undefined;

    try {
      for (const definition of changedDefinitions) {
        const entityId = this.entityIds[definition.key]!;
        const value = draft[definition.key];

        if (definition.type === "number") {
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

      // Earlier service calls may have succeeded, so reload actual backend values.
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
    const response = await this.hass.callWS<OptionsResponse>({
      type: "solark/get_options",
      entry_id: this.configEntryId,
    });

    this.options = response.options;
    this.definitions = response.definitions;
    this._draft = { ...response.options };

    this.dispatchEvent(
      new CustomEvent<OptionsData>("options-updated", {
        detail: response.options,
        bubbles: true,
        composed: true,
      }),
    );
  }

  private _optionValue(key: string): OptionValue | undefined {
    return this._draft?.[key] ?? this.options?.[key];
  }

  protected render() {
    return html`
      <ha-card header="Configuration Options">
        <div class="content">
          ${this.definitions.map(
      (definition) => html`
              <div class="option">
                <div class="description">
                  <div class="name">${this._label(definition)}</div>
                  <div class="secondary">
                    ${this._description(definition)}
                  </div>
                </div>

                ${definition.type === "boolean"
          ? html`
                      <ha-switch
                        .checked=${this._optionValue(definition.key) ?? false}
                        .disabled=${this._saving}
                        @change=${(ev: Event) =>
              this._setBoolean(definition.key, ev)}
                      ></ha-switch>
                    `
          : html`
                      <ha-input
                        type="number"
                        min=${definition.min}
                        max=${definition.max}
                        .value=${String(
            this._optionValue(definition.key) ??
            definition.default,
          )}
                        .disabled=${this._saving}
                        @change=${(ev: Event) =>
              this._setNumber(definition.key, ev)}
                      ></ha-input>
                    `}
              </div>
            `,
    )}

          ${this._error
        ? html`
                <div class="error">${this._error}</div>
              `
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

  static styles = [
    solarkStyles,
    css`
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
        margin-top: 12px;
      }
    `,
  ];
}

if (!customElements.get("solark-options")) {
  customElements.define("solark-options", SolArkOptions);
}
