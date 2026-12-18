import { LitElement, html, css, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";
import { solarkStyles } from "../styles/solark.styles.js";
import { getEntityData } from "../entity-data.js";
import type { EntityDataResponse } from "../entity-data.js";

type DiagnosticsView =
  | "entities"
  | "translations"
  | "time_of_use";

export class SolarkDiagnostics extends LitElement {
  @property({ attribute: false })
  public hass?: HomeAssistant;

  @property()
  public configEntryId = "";

  @state()
  private _entityData?: EntityDataResponse;

  @state()
  private _time_of_use_data?: unknown;

  @state()
  private _view: DiagnosticsView = "entities";

  @state()
  private _loading = false;

  @state()
  private _error?: string;

  @state()
  private _copyStatus?: string;

  protected updated(changed: Map<string, unknown>) {
    if (
      (changed.has("hass") || changed.has("configEntryId")) &&
      this.hass &&
      this.configEntryId &&
      !this._entityData &&
      !this._loading
    ) {
      void this._loadEntityData();
    }
  }

  private async _loadEntityData(): Promise<void> {
    if (!this.hass || this._loading) return;

    this._loading = true;
    this._error = undefined;

    try {
      this._entityData = await getEntityData(
        this.hass,
        this.configEntryId,
      );
    } catch (error) {
      this._error = `Could not load entity data: ${String(error)}`;
    } finally {
      this._loading = false;
    }
  }

  private async _loadTimeOfUseData(): Promise<void> {
    if (!this.hass || this._loading) return;

    this._loading = true;
    this._error = undefined;
    this._copyStatus = undefined;

    try {
      this._time_of_use_data = await this.hass.callWS({
        type: "solark/get_time_of_use",
        entry_id: this.configEntryId,
      });

      this._view = "time_of_use";
    } catch (error) {
      this._error = `Unable to load Time of Use data: ${String(error)}`;
    } finally {
      this._loading = false;
    }
  }

  private _selectView(view: DiagnosticsView): void {
    this._view = view;
    this._error = undefined;
    this._copyStatus = undefined;
  }

  private _getDisplayedData(): unknown {
    switch (this._view) {
      case "entities":
        return this._entityData?.entities ?? [];

      case "translations":
        return this._entityData?.translations ?? {};

      case "time_of_use":
        return this._time_of_use_data ?? null;
    }
  }

  private async _copyToClipboard(): Promise<void> {
    try {
      const json = JSON.stringify(
        this._getDisplayedData(),
        null,
        2,
      );

      await navigator.clipboard.writeText(json);

      this._copyStatus = "Copied to clipboard.";
    } catch (error) {
      this._copyStatus = `Copy failed: ${String(error)}`;
    }
  }

  private _getViewTitle(): string {
    switch (this._view) {
      case "entities":
        return "Registered Entities";

      case "translations":
        return "Translations JSON";

      case "time_of_use":
        return "Time of Use Diagnostics";
    }
  }

  protected render() {
    const data = this._getDisplayedData();

    return html`
      <ha-card header="Diagnostics">
        <div class="content">
          <div class="toolbar">
            <button
              aria-pressed=${this._view === "entities"}
              @click=${() => this._selectView("entities")}
              ?disabled=${!this._entityData}
            >
              Registered Entities
            </button>

            <button
              aria-pressed=${this._view === "translations"}
              @click=${() => this._selectView("translations")}
              ?disabled=${!this._entityData}
            >
              Get Translations JSON
            </button>

            <button
              aria-pressed=${this._view === "time_of_use"}
              @click=${this._loadTimeOfUseData}
              ?disabled=${this._loading || !this.hass || !this.configEntryId}
            >
              Get TOU JSON
            </button>

            <button
              class="copy-button"
              @click=${this._copyToClipboard}
              ?disabled=${data === null || data === undefined || this._loading}
            >
              Copy to Clipboard
            </button>
          </div>

          ${this._loading
        ? html`<div class="status">Loading...</div>`
        : nothing}

          ${this._error
        ? html`<div class="status error">${this._error}</div>`
        : nothing}

          ${this._copyStatus
        ? html`<div class="status">${this._copyStatus}</div>`
        : nothing}

          <h3>${this._getViewTitle()}</h3>

          <pre>${JSON.stringify(data, null, 2)}</pre>
        </div>
      </ha-card>
    `;
  }


  static styles = [
    solarkStyles,
    css`
      button[aria-pressed="true"] {
        color: var(--text-primary-color);
        background: var(--primary-color);
      }

      .copy-button {
        margin-left: auto;
      }

      .status {
        margin: 12px 0;
        color: var(--secondary-text-color);
      }

      pre {
        overflow: auto;
        max-height: 70vh;
        padding: 16px;
        background: var(--secondary-background-color);
        border-radius: 4px;
        font-size: 12px;
        line-height: 1.5;
        white-space: pre;
        tab-size: 2;
      }
    `,
  ];
}

if (!customElements.get("solark-diagnostics")) {
  customElements.define("solark-diagnostics", SolarkDiagnostics);
}
