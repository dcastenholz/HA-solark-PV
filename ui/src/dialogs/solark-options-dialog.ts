import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import type { HomeAssistant } from "custom-card-helpers";
import "../components/solark-options.js";

import type {
    OptionDefinition,
    OptionsData,
} from "../option-types.js";

const OPTIONS_DOCUMENTATION_URL =
    "https://github.com/dcastenholz/HA-solark-PV";

export type SolarkOptionsDialogParams = {
    hass: HomeAssistant;
    configEntryId: string;
    options: OptionsData;
    definitions: OptionDefinition[];
    entityIds: Record<string, string | null>;
    onOptionsUpdated: (options: OptionsData) => void;
};

export class SolarkOptionsDialog extends LitElement {
    public dialogNext = true as const;

    @property({ attribute: false })
    public params?: SolarkOptionsDialogParams;

    @state()
    private _open = true;

    static styles = css`
        :host {
        display: block;
        }

        ha-dialog {
        --ha-dialog-width: 580px;
        --ha-dialog-border-radius: 28px;
        }

        .header-help {
        color: var(--secondary-text-color);
        }

        .content {
        min-width: 0;
        }
    `;

    public closeDialog(): boolean {
        this._open = false;
        return true;
    }

    private _handleClosed = (): void => {
        this.dispatchEvent(
            new CustomEvent("dialog-closed", {
                bubbles: true,
                composed: true,
                detail: {
                    dialog: this.localName,
                },
            }),
        );

        this.remove();
    };

    private _handleOptionsUpdated(
        event: CustomEvent<OptionsData>,
    ): void {
        this.params?.onOptionsUpdated(event.detail);
    }

    private _handleOptionsSaved = (): void => {
        this._open = false;
    };

    protected render() {
        if (!this.params) {
            return nothing;
        }

        const {
            hass,
            configEntryId,
            options,
            definitions,
            entityIds,
        } = this.params;

        return html`
      <ha-dialog
        .open=${this._open}
        header-title="Options"
        @closed=${this._handleClosed}
      >
        <ha-icon-button
        slot="headerActionItems"
        class="header-help"
        .label=${"Help"}
        @click=${() =>
                window.open(
                    OPTIONS_DOCUMENTATION_URL,
                    "_blank",
                    "noopener,noreferrer",
                )}
        >
            <ha-icon icon="mdi:help-circle-outline"></ha-icon>
        </ha-icon-button>
        <div class="content">
          <solark-options
            .hass=${hass}
            .configEntryId=${configEntryId}
            .options=${options}
            .definitions=${definitions}
            .entityIds=${entityIds}
            @options-updated=${this._handleOptionsUpdated}
            @options-saved=${this._handleOptionsSaved}
          ></solark-options>
        </div>
      </ha-dialog>
    `;
    }
}

if (!customElements.get("dialog-solark-options")) {
    customElements.define(
        "dialog-solark-options",
        SolarkOptionsDialog,
    );
}

declare global {
    interface HTMLElementTagNameMap {
        "dialog-solark-options": SolarkOptionsDialog;
    }
}