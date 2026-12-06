import { LitElement, html, css, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";
import "./components/solark-options.js";

type SolArkOptionsData = {
  read_time_of_use_registers: boolean;
  enable_register_writes: boolean;
  enable_extended_data_metrics: boolean;
  max_registers_per_read: number;
};

type SolArkOptionKey = keyof SolArkOptionsData;
type SolArkOptionEntityIds = Record<SolArkOptionKey, string | null>;
type EntityRegistryEntry = {
  entity_id: string;
  unique_id: string;
  platform: string;
  config_entry_id: string | null;
};

type ConfigEntry = {
  entry_id: string;
  domain: string;
  options: SolArkOptionsData;
  optionEntityIds: SolArkOptionEntityIds;
};

export class SolarkPanel extends LitElement {
  @property({ attribute: false })
  public hass?: HomeAssistant;

  @state()
  private _view: "overview" | "options" = "overview";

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
      gap: 8px;
      padding: 16px 16px 0;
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
        const [options, entities] = await Promise.all([
          this.hass.callWS<SolArkOptionsData>({
            type: "solark/get_options",
            entry_id: entry.entry_id,
          }),
          this.hass.callWS<EntityRegistryEntry[]>({
            type: "config/entity_registry/list",
          }),
        ]);
        const optionKeys: SolArkOptionKey[] = [
          "read_time_of_use_registers",
          "enable_register_writes",
          "enable_extended_data_metrics",
          "max_registers_per_read",
        ];
        const entityIds = Object.fromEntries(
          optionKeys.map((key) => {
            const entityDomain =
              key === "max_registers_per_read" ? "number" : "switch";
            const entity = entities.find(
              (candidate) =>
                candidate.config_entry_id === entry.entry_id &&
                candidate.platform === "solark" &&
                candidate.unique_id === `${entry.entry_id}_${key}` &&
                candidate.entity_id.startsWith(`${entityDomain}.`),
            );
            return [key, entity?.entity_id ?? null];
          }),
        ) as SolArkOptionEntityIds;
        this._entry = {
          ...entry,
          options,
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

  private _handleOptionsUpdated(event: CustomEvent<SolArkOptionsData>) {
    if (this._entry) {
      this._entry = { ...this._entry, options: event.detail };
    }
  }

  render() {
    return html`
      <nav aria-label="Sol-Ark panel">
        <button
          aria-current=${this._view === "overview" ? "page" : nothing}
          @click=${() => (this._view = "overview")}
        >Overview</button>
        <button
          aria-current=${this._view === "options" ? "page" : nothing}
          @click=${() => (this._view = "options")}
        >Options</button>
      </nav>
      ${this._view === "overview"
        ? html`<div class="banner">
            Sol-Ark Integration
            <button type="button" @click=${() => window.location.reload()}>
              Reload UI files
            </button>
          </div>`
        : this._entry && this.hass
          ? html`<solark-options
              .hass=${this.hass}
              .configEntryId=${this._entry.entry_id}
              .options=${this._entry.options}
              .entityIds=${this._entry.optionEntityIds}
              @options-updated=${(event: CustomEvent<SolArkOptionsData>) =>
                this._handleOptionsUpdated(event)}
            ></solark-options>`
          : html`<div class="banner">${this._entryError ?? "Loading Sol-Ark options…"}</div>`}
    `;
  }
}

if (!customElements.get("solark-panel")) {
  customElements.define("solark-panel", SolarkPanel);
}
