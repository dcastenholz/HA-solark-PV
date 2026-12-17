import { LitElement, html, css, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";
import "./components/solark-options.js";
import "./components/solark-tou.js";
import "./components/solark-diagnostics.js";
import type { OptionDefinition, OptionsData, OptionsResponse } from "./option-types.js";

type EntityRegistryEntry = {
  entity_id: string;
  unique_id: string;
  platform: string;
  config_entry_id: string | null;
};

type ConfigEntry = {
  entry_id: string;
  domain: string;
  options: OptionsData;
  definitions: OptionDefinition[];
  optionEntityIds: Record<string, string | null>;
};

export class SolarkPanel extends LitElement {
  @property({ attribute: false })
  public hass?: HomeAssistant;

  @state()
  private _view: "overview" | "options" | "tou" | "diagnostics" = "overview";

  @state()
  private _entry?: ConfigEntry;

  @state()
  private _entryError?: string;

  private _loadingEntry = false;

  static styles = css`
    .banner {
      padding: 24px;
      margin: 16px;
      background: var(--primary-color);
      color: white;
      border-radius: 8px;
      font-size: 20px;
      font-weight: bold;
    }

    nav {
      display: flex;
      flex-wrap: nowrap;
      gap: 8px;
      padding: 16px 16px 0;
      overflow-x: auto;
    }

    nav button {
      flex: 0 0 auto;
      white-space: nowrap;
    }

    button {
      border: 0;
      border-radius: 4px;
      padding: 10px 16px;
      color: var(--primary-text-color);
      background: var(--secondary-background-color);
      cursor: pointer;
    }

    button[aria-current="page"] {
      color: var(--text-primary-color);
      background: var(--primary-color);
    }
  `;

  protected updated(changed: Map<string, unknown>) {
    if (changed.has("hass") && this.hass && !this._entry && !this._entryError) {
      void this._loadEntry();
    }
  }

  private async _loadEntry() {
    if (!this.hass || this._loadingEntry) return;

    this._loadingEntry = true;

    try {
      const entries = await this.hass.callWS<ConfigEntry[]>({
        type: "config_entries/get",
        domain: "solark",
      });

      if (entries.length === 1 && entries[0].domain === "solark") {
        const entry = entries[0];

        const [optionsResponse, entities] = await Promise.all([
          this.hass.callWS<OptionsResponse>({
            type: "solark/get_options",
            entry_id: entry.entry_id,
          }),
          this.hass.callWS<EntityRegistryEntry[]>({
            type: "config/entity_registry/list",
          }),
        ]);

        const entityIds = Object.fromEntries(
          optionsResponse.definitions.map(({ key, type }) => {
            const entityDomain = type === "number" ? "number" : "switch";

            const entity = entities.find(
              (candidate) =>
                candidate.config_entry_id === entry.entry_id &&
                candidate.platform === "solark" &&
                candidate.unique_id === `${entry.entry_id}_${key}` &&
                candidate.entity_id.startsWith(`${entityDomain}.`),
            );

            return [key, entity?.entity_id ?? null];
          }),
        );

        this._entry = {
          ...entry,
          options: optionsResponse.options,
          definitions: optionsResponse.definitions,
          optionEntityIds: entityIds,
        };
      } else {
        this._entryError = entries.length
          ? "Multiple Sol-Ark entries were found; options cannot be selected safely."
          : "No Sol-Ark configuration entry was found.";
      }
    } catch (error) {
      this._entryError = `Could not load Sol-Ark options: ${String(error)}`;
    } finally {
      this._loadingEntry = false;
    }
  }

  private _handleOptionsUpdated(event: CustomEvent<OptionsData>) {
    if (this._entry) {
      this._entry = { ...this._entry, options: event.detail };

      if (
        !event.detail.read_time_of_use_registers &&
        this._view === "tou"
      ) {
        this._view = "overview";
      }
    }
  }

  render() {
    const showTou =
      this._entry?.options.read_time_of_use_registers === true;

    return html`
      <nav aria-label="Sol-Ark panel">
        <button
          aria-current=${this._view === "overview" ? "page" : nothing}
          @click=${() => (this._view = "overview")}
        >
          Overview
        </button>

        <button
          aria-current=${this._view === "options" ? "page" : nothing}
          @click=${() => (this._view = "options")}
        >
          Options
        </button>

        ${showTou
        ? html`
              <button
                aria-current=${this._view === "tou" ? "page" : nothing}
                @click=${() => (this._view = "tou")}
              >
                Time of Use
              </button>
            `
        : nothing}

        <button
          aria-current=${this._view === "diagnostics" ? "page" : nothing}
          @click=${() => (this._view = "diagnostics")}
        >
          Diagnostics
        </button>
      </nav>

      ${this._view === "overview"
        ? html`
            <div class="banner">
              Sol-Ark Integration
              <button
                type="button"
                @click=${() => window.location.reload()}
              >
                Reload UI files
              </button>
            </div>
          `
        : this._entry && this.hass
          ? this._view === "options"
            ? html`
                <solark-options
                  .hass=${this.hass}
                  .configEntryId=${this._entry.entry_id}
                  .options=${this._entry.options}
                  .definitions=${this._entry.definitions}
                  .entityIds=${this._entry.optionEntityIds}
                  @options-updated=${(event: CustomEvent<OptionsData>) =>
                this._handleOptionsUpdated(event)}
                ></solark-options>
              `
            : this._view === "tou" && showTou
              ? html`
                  <solark-tou
                    .hass=${this.hass}
                    .configEntryId=${this._entry.entry_id}
                  ></solark-tou>
                `
              : this._view === "diagnostics"
                ? html`
                    <solark-tou-diagnostics
                      .hass=${this.hass}
                      .entryId=${this._entry.entry_id}
                      title="Time of Use Diagnostics"
                    ></solark-tou-diagnostics>
                    <solark-diagnostics
                      .hass=${this.hass}
                      .configEntryId=${this._entry.entry_id}
                    ></solark-diagnostics>
                  `
                : nothing
          : html`
              <div class="banner">
                ${this._entryError ?? "Loading Sol-Ark settings…"}
              </div>
            `}
    `;
  }
}

if (!customElements.get("solark-panel")) {
  customElements.define("solark-panel", SolarkPanel);
}