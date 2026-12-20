import { LitElement, html, css } from "lit";
import { property } from "lit/decorators.js";

import { solarkStyles } from "../styles/solark.styles.js";

import type {
    SolArkLocalize,
    SolArkTranslationCategory,
} from "../translation.js";

import { solArkTranslate } from "../translation.js";

import type { TimeOfUse } from "../types/time_of_use.js";

type TimeOfUseTranslations = Partial<
    Record<SolArkTranslationCategory, SolArkLocalize>
>;

type TimeOfUseEnabled = TimeOfUse["enabled"];

type TimeOfUseEnabledField = keyof TimeOfUseEnabled;

export interface TimeOfUseEnabledChange {
    field: TimeOfUseEnabledField;
    value: boolean;
}

const WEEKDAYS: {
    field: Exclude<TimeOfUseEnabledField, "enabled">;
    key: string;
    fallback: string;
}[] = [
        { field: "monday_enabled", key: "monday", fallback: "Monday" },
        { field: "tuesday_enabled", key: "tuesday", fallback: "Tuesday" },
        { field: "wednesday_enabled", key: "wednesday", fallback: "Wednesday" },
        { field: "thursday_enabled", key: "thursday", fallback: "Thursday" },
        { field: "friday_enabled", key: "friday", fallback: "Friday" },
        { field: "saturday_enabled", key: "saturday", fallback: "Saturday" },
        { field: "sunday_enabled", key: "sunday", fallback: "Sunday" },
    ];

export class SolArkTimeOfUseEnabled extends LitElement {
    @property({ attribute: false })
    public enabled!: TimeOfUseEnabled;

    @property({ attribute: false })
    public translations: TimeOfUseTranslations = {};

    @property({ type: Boolean })
    public disabled = false;

    private _t(
        category: SolArkTranslationCategory,
        key: string,
        fallback: string,
    ): string {
        return solArkTranslate(
            this.translations[category],
            category,
            key,
            fallback,
        );
    }

    private _emitChange(
        field: TimeOfUseEnabledField,
        event: Event,
    ): void {
        const target = event.currentTarget as HTMLElement & {
            checked: boolean;
        };

        this.dispatchEvent(
            new CustomEvent<TimeOfUseEnabledChange>("enabled-changed", {
                detail: {
                    field,
                    value: target.checked,
                },
                bubbles: true,
                composed: true,
            }),
        );
    }

    protected render() {
        if (!this.enabled) return html``;

        return html`
            <section class="enabled">
                <div class="master">
                    <span class="master-label">
                        ${this._t(
            "ui_panel",
            "solark_time_of_use.enabled",
            "Enable Time of Use",
        )}
                    </span>

                    <ha-switch
                        .checked=${this.enabled.enabled}
                        .disabled=${this.disabled}
                        aria-label=${this._t(
            "ui_panel",
            "solark_time_of_use.enabled",
            "Enable Time of Use",
        )}
                        @change=${(event: Event) =>
                this._emitChange("enabled", event)}
                    ></ha-switch>
                </div>

                <div class="weekdays-label">
                    ${this._t(
                    "ui_panel",
                    "solark_time_of_use.active_days",
                    "Active Days",
                )}
                </div>

                <div class="weekdays">
                    ${WEEKDAYS.map(
                    ({ field, key, fallback }) => html`
                            <label class="weekday">
                                <span>
                                    ${this._t(
                        "ui_panel",
                        `solark_time_of_use.${key}`,
                        fallback,
                    )}
                                </span>

                                <input
                                    type="checkbox"
                                    .checked=${this.enabled[field]}
                                    .disabled=${this.disabled}
                                    @change=${(event: Event) =>
                            this._emitChange(field, event)}
                                />
                            </label>
                        `,
                )}
                </div>
            </section>
        `;
    }

    static styles = [
        solarkStyles,
        css`
            .enabled {
                padding: 12px 0;
                border-bottom: 1px solid var(--divider-color);
            }

            .master {
                display: flex;
                align-items: center;
                gap: 12px;
                padding-bottom: 16px;
            }

            .master-label {
                color: var(--primary-text-color);
                font-size: 14px;
            }

            .weekdays-label {
                margin-bottom: 10px;
                color: var(--primary-text-color);
                font-weight: 500;
            }

            .weekdays {
                display: grid;
                grid-template-columns: repeat(7, minmax(0, 1fr));
                gap: 8px;
            }

            .weekday {
                display: flex;
                flex-direction: column;
                align-items: center;
                gap: 8px;
                color: var(--secondary-text-color);
                font-size: 13px;
            }

            .weekday input[type="checkbox"] {
                width: 18px;
                height: 18px;
                margin: 0;
                accent-color: var(--primary-color);
                cursor: pointer;
            }

            .weekday input[type="checkbox"]:disabled {
                cursor: default;
            }
        `,
    ];
}

if (!customElements.get("solark-time-of-use-enabled")) {
    customElements.define(
        "solark-time-of-use-enabled",
        SolArkTimeOfUseEnabled,
    );
}