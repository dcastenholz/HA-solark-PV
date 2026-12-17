import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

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

  private _translate(
    definition: OptionDefinition,
    translationType: "data" | "data_description",
  ): string {
    const key =
      `component.solark.options.step.init.${translationType}.${definition.key}`;

    const translated = this._localize?.(key);

    return translated && translated !== key ? translated : "";
  }

  private _label(definition: OptionDefinition): string {
    return this._translate(definition, "data") || definition.key;
  }

  private _description(definition: OptionDefinition): string {
    return this._translate(definition, "data_description");
  }

  private _setOption(key: string, event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    const definition = this.definitions.find((item) => item.key === key);

    if (!definition) return;

    let value: OptionValue;

    if (definition.type === "boolean") {
      value = (target as unknown as { checked: boolean }).checked;
    } else {
      if (target.value === "") return;

      const number = Number(target.value);

      if (!Number.isFinite(number)) return;

      value = number;
    }

    this._draft = {
      ...(this._draft ?? this.options),
      [key]: value,
    };

    this._error = undefined;
  }

  private _hasChanges(): boolean {
    return this.definitions.some(
      ({ key }) => this._draft?.[key] !== this.options?.[key],
    );
  }

  private _validate(
    definitions: OptionDefinition[],
    draft: OptionsData,
  ): boolean {
    for (const definition of definitions) {
      const value = draft[definition.key];

      if (definition.type !== "number") continue;

      if (
        typeof value !== "number" ||
        !Number.isInteger(value) ||
        (definition.min !== undefined && value < definition.min) ||
        (definition.max !== undefined && value > definition.max)
      ) {
        this._error =
          `${this._label(definition)} must be between ${definition.min} and ${definition.max}.`;

        return false;
      }
    }

    return true;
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

    if (!this._validate(changedDefinitions, draft)) return;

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

      this.dispatchEvent(
        new CustomEvent("options-saved", {
          bubbles: true,
          composed: true,
        }),
      );
    } catch (err) {
      this._error = String(err);

      // Some service calls may have succeeded.
      await this._refreshOptions();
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
      <div class="content">
        ${this.definitions.map((definition) =>
      definition.type === "boolean"
        ? html`
                <div class="boolean-option">
                  <div class="description">
                    <div class="name">${this._label(definition)}</div>
                    <div class="secondary">
                      ${this._description(definition)}
                    </div>
                  </div>

                  <ha-switch
                    .checked=${this._optionValue(definition.key) ?? false}
                    .disabled=${this._saving}
                    @change=${(ev: Event) =>
            this._setOption(definition.key, ev)}
                  ></ha-switch>
                </div>
              `
        : html`
                <div class="number-option">
                  <ha-input
                    type="number"
                    .label=${this._label(definition)}
                    .min=${definition.min}
                    .max=${definition.max}
                    .value=${String(
          this._optionValue(definition.key) ??
          definition.default,
        )}
                    .disabled=${this._saving}
                    @change=${(ev: Event) =>
            this._setOption(definition.key, ev)}
                  ></ha-input>
                  <div class="secondary">
                    ${this._description(definition)}
                  </div>
                </div>
              `,
    )}

        ${this._error
        ? html`<div class="error">${this._error}</div>`
        : nothing}

        <div class="actions">
          <ha-button
            appearance="filled"
            .disabled=${this._saving || !this._hasChanges()}
            @click=${this._save}
          >
            Submit
          </ha-button>
        </div>
      </div>
    `;
  }

  static styles = css`
    :host {
      display: block;
    }

    .content {
      display: flex;
      flex-direction: column;
    }

    .boolean-option {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 24px;
      min-height: 80px;
    }

    .description {
      flex: 1;
      min-width: 0;
    }

    .name {
      font-size: 14px;
      font-weight: 500;
      color: var(--primary-text-color);
    }

    .secondary {
      font-size: 12px;
      color: var(--secondary-text-color);
      margin-top: 8px;
      line-height: 1.4;
    }

    ha-switch {
      flex-shrink: 0;
    }

    .number-option {
      display: flex;
      flex-direction: column;
      margin-top: 16px;
    }

    ha-input {
      width: 100%;
    }

    .number-option .secondary {
      margin: 4px 12px 0;
    }

    .actions {
      display: flex;
      justify-content: flex-end;
      margin-top: 40px;
    }

    .error {
      color: var(--error-color);
      margin-top: 16px;
      font-size: 14px;
    }
  `;
}

if (!customElements.get("solark-options")) {
  customElements.define("solark-options", SolArkOptions);
}