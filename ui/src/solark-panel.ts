import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import type { HomeAssistant } from "custom-card-helpers";

import "./components/solark-tou.js";
import "./components/solark-time-of-use.js";
import "./components/solark-diagnostics.js";

import { solarkStyles } from "./styles/solark.styles.js";

import type {
  OptionDefinition,
  OptionsData,
  OptionsResponse,
} from "./option-types.js";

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

type PanelView =
  | "overview"
  | "tou"
  | "time-of-use"
  | "diagnostics";

type TabShowEvent = CustomEvent<{
  name: string;
}>;

type MenuSelectEvent = CustomEvent<{
  item: {
    value: string;
  };
}>;

export class SolarkPanel extends LitElement {
  @property({ attribute: false })
  public hass?: HomeAssistant;

  @property({ type: Boolean, reflect: true })
  public narrow = false;

  @state()
  private _view: PanelView = "overview";

  @state()
  private _entry?: ConfigEntry;

  @state()
  private _entryError?: string;

  private _loadingEntry = false;

  static styles = [
    solarkStyles,
    css`
      :host {
        display: block;
        height: 100%;
        padding: 0;
      }
    `,
  ];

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

  private _showOptions = (): void => {
    if (!this.hass || !this._entry) return;

    this.dispatchEvent(
      new CustomEvent("show-dialog", {
        bubbles: true,
        composed: true,
        detail: {
          dialogTag: "dialog-solark-options",
          dialogImport: () => import("./dialogs/solark-options-dialog.js"),
          dialogParams: {
            hass: this.hass,
            configEntryId: this._entry.entry_id,
            options: this._entry.options,
            definitions: this._entry.definitions,
            entityIds: this._entry.optionEntityIds,
            onOptionsUpdated: (options: OptionsData) => {
              this._handleOptionsUpdated(options);
            },
          },
        },
      }),
    );
  };

  private _handleOptionsUpdated(options: OptionsData) {
    if (!this._entry) return;

    this._entry = {
      ...this._entry,
      options,
    };

    if (
      !options.read_time_of_use_registers &&
      (this._view === "tou" || this._view === "time-of-use")
    ) {
      this._view = "overview";
    }
  }

  private _handleTabShow(event: TabShowEvent) {
    const view = event.detail.name;

    if (
      ["overview", "tou", "time-of-use", "diagnostics"].includes(view)
    ) {
      this._view = view as PanelView;
    }
  }

  private _handleMenuSelect(event: MenuSelectEvent) {
    switch (event.detail.item.value) {
      case "reload-ui":
        window.location.reload();
        break;
    }
  }

  private _renderHeader(showTou: boolean) {
    return html`
      <ha-top-app-bar-fixed .narrow=${this.narrow}>
        <div slot="title">Sol-Ark</div>

        <ha-icon-button
          slot="actionItems"
          .label=${"Options"}
          @click=${this._showOptions}
        >
          <ha-icon icon="mdi:cog-outline"></ha-icon>
        </ha-icon-button>

        <ha-dropdown
          slot="actionItems"
          placement="bottom-end"
          @wa-select=${this._handleMenuSelect}
        >
          <ha-icon-button
            slot="trigger"
            .path=${"M12,8A2,2 0 1,0 12,12A2,2 0 1,0 12,8 M12,2A2,2 0 1,0 12,6A2,2 0 0,0 12,2 M12,14A2,2 0 1,0 12,18A2,2 0 0,0 12,14"}
            .label=${"Menu"}
          ></ha-icon-button>

          <ha-dropdown-item value="reload-ui">
            Reload UI files
          </ha-dropdown-item>
        </ha-dropdown>

        ${this._renderNavigation(showTou)}

        ${this._renderContent(showTou)}
      </ha-top-app-bar-fixed>
    `;
  }

  private _renderNavigation(showTou: boolean) {
    const views: { id: PanelView; label: string }[] = [
      { id: "overview", label: "Overview" },
    ];

    if (showTou) {
      views.push(
        { id: "tou", label: "Old Time of Use" },
        { id: "time-of-use", label: "Time of Use" },
      );
    }

    views.push({
      id: "diagnostics",
      label: "Diagnostics",
    });

    return html`
      <ha-tab-group
        slot="subRow"
        .active=${this._view}
        @wa-tab-show=${this._handleTabShow}
      >
        ${views.map(
      ({ id, label }) => html`
            <ha-tab-group-tab
              slot="nav"
              panel=${id}
              .active=${this._view === id}
            >
              ${label}
            </ha-tab-group-tab>
          `,
    )}
      </ha-tab-group>
    `;
  }

  private _renderContent(showTou: boolean) {
    if (this._view === "overview") {
      return html`
        <div class="banner">
          Sol-Ark Integration
        </div>
      `;
    }

    if (!this._entry || !this.hass) {
      return html`
        <div class="banner">
          ${this._entryError ?? "Loading Sol-Ark settings…"}
        </div>
      `;
    }

    switch (this._view) {
      case "tou":
        return showTou
          ? html`
              <solark-tou
                .hass=${this.hass}
                .configEntryId=${this._entry.entry_id}
              ></solark-tou>
            `
          : nothing;

      case "time-of-use":
        return showTou
          ? html`
              <solark-time-of-use
                .hass=${this.hass}
                .configEntryId=${this._entry.entry_id}
              ></solark-time-of-use>
            `
          : nothing;

      case "diagnostics":
        return html`
          <solark-diagnostics
            .hass=${this.hass}
            .configEntryId=${this._entry.entry_id}
          ></solark-diagnostics>
        `;

      default:
        return nothing;
    }
  }

  protected render() {
    const showTou =
      this._entry?.options.read_time_of_use_registers === true;

    return this._renderHeader(showTou);
  }
}

if (!customElements.get("solark-panel")) {
  customElements.define("solark-panel", SolarkPanel);
}