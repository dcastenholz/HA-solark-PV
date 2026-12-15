import { LitElement, html, css, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";
import { getEntityData } from "../entity-data.js";
import type { EntityDataResponse } from "../entity-data.js";

type DiagnosticsView = "entities" | "translations" | "tou";

export class SolarkDiagnostics extends LitElement {
    @property({ attribute: false })
    public hass?: HomeAssistant;

    @property()
    public configEntryId = "";

    @state()
    private _entityData?: EntityDataResponse;

    @state()
    private _touData?: unknown;

    @state()
    private _view: DiagnosticsView = "entities";

    @state()
    private _loading = false;

    @state()
    private _error?: string;

    @state()
    private _copyStatus?: string;

    static styles = css`
    :host {
      display: block;
      padding: 16px;
    }

    .container {
      background: var(--card-background-color);
      border-radius: 8px;
      padding: 16px;
    }

    .toolbar {
      display: flex;
      flex-wrap: nowrap;
      gap: 8px;
      margin-bottom: 16px;
      overflow-x: auto;
    }

    button {
      flex: 0 0 auto;
      border: 0;
      border-radius: 4px;
      padding: 10px 16px;
      color: var(--primary-text-color);
      background: var(--secondary-background-color);
      cursor: pointer;
      white-space: nowrap;
    }

    button[aria-pressed="true"] {
      color: var(--text-primary-color);
      background: var(--primary-color);
    }

    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    .copy-button {
      margin-left: auto;
    }

    .status {
      margin: 12px 0;
      color: var(--secondary-text-color);
    }

    .error {
      color: var(--error-color);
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

    h2 {
      margin-top: 0;
    }
  `;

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

    private async _loadEntityData() {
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

    private async _loadTouData() {
        if (!this.hass) return;

        this._loading = true;
        this._error = undefined;
        this._copyStatus = undefined;

        try {
            this._touData = await this.hass.callWS({
                type: "solark/get_tou",
                entry_id: this.configEntryId,
            });

            this._view = "tou";
        } catch (error) {
            this._error = `Could not load TOU data: ${String(error)}`;
        } finally {
            this._loading = false;
        }
    }

    private _selectView(view: DiagnosticsView) {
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

            case "tou":
                return this._touData ?? null;
        }
    }

    private async _copyToClipboard() {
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

            case "tou":
                return "Time of Use JSON";
        }
    }

    render() {
        const data = this._getDisplayedData();

        return html`
      <div class="container">
        <h2>Diagnostics</h2>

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
            aria-pressed=${this._view === "tou"}
            @click=${this._loadTouData}
            ?disabled=${this._loading}
          >
            Get TOU JSON
          </button>

          <button
            class="copy-button"
            @click=${this._copyToClipboard}
            ?disabled=${data === null || data === undefined}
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
    `;
    }
}

if (!customElements.get("solark-diagnostics")) {
    customElements.define("solark-diagnostics", SolarkDiagnostics);
}