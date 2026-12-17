import { LitElement, html, css } from "lit";
import { property } from "lit/decorators.js";

interface HomeAssistant {
  callWS<T>(message: Record<string, unknown>): Promise<T>;
}

export class SolArkDiagnostics extends LitElement {
  @property()
  public title = "Diagnostics";

  @property()
  public emptyMessage = "No diagnostic information available.";

  @property()
  public content = "";

  @property({ type: Boolean })
  public showCopy = true;

  @property({ attribute: false })
  public hass?: HomeAssistant;

  @property({ attribute: "entry-id" })
  public entryId = "";

  @property({ type: Boolean })
  public loading = false;

  private async _loadTou(): Promise<void> {
    if (!this.hass || !this.entryId || this.loading) return;

    this.loading = true;
    this.content = "";

    try {
      const response = await this.hass.callWS<Record<string, unknown>>({
        type: "solark/get_tou_diagnostics",
        entry_id: this.entryId,
      });

      this.content = JSON.stringify(response, null, 2);
    } catch (error) {
      console.error("[SolArk Diagnostics] Failed to load TOU:", error);

      this.content =
        error instanceof Error
          ? `Unable to load Time of Use diagnostics:\n${error.message}`
          : "Unable to load Time of Use diagnostics.";
    } finally {
      this.loading = false;
    }
  }

  private async _copy(): Promise<void> {
    if (!this.content) return;

    try {
      await navigator.clipboard.writeText(this.content);
      console.debug("[SolArk Diagnostics] Copied diagnostics.");
    } catch (error) {
      console.error("[SolArk Diagnostics] Copy failed:", error);
    }
  }

  protected render() {
    return html`
      <details>
        <summary>${this.title}</summary>

        <div class="diagnostics">
          <div class="actions">
            <ha-button
              .disabled=${this.loading || !this.hass || !this.entryId}
              @click=${this._loadTou}
            >
              ${this.loading ? "Loading..." : "Load Time of Use"}
            </ha-button>

            ${this.showCopy
        ? html`
                  <ha-button
                    .disabled=${!this.content || this.loading}
                    @click=${this._copy}
                  >
                    Copy
                  </ha-button>
                `
        : ""}
          </div>

          <pre>${this.content || this.emptyMessage}</pre>
        </div>
      </details>
    `;
  }

  static styles = css`
    details {
      margin-top: 20px;
      border-top: 1px solid var(--divider-color);
      padding-top: 12px;
    }

    summary {
      cursor: pointer;
      color: var(--primary-text-color);
      font-weight: 500;
    }

    .diagnostics {
      margin-top: 12px;
      padding: 12px;
      overflow-x: auto;
      background: var(--secondary-background-color);
      border-radius: 4px;
    }

    pre {
      margin: 0;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      font-size: 12px;
      color: var(--primary-text-color);
    }

    .actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      padding-bottom: 12px;
    }
  `;
}

if (!customElements.get("solark-tou-diagnostics")) {
  customElements.define("solark-tou-diagnostics", SolArkDiagnostics);
}