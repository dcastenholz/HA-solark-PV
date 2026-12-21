import { css } from "lit";

export const solArkTimeOfUseStyles = css`
    ha-card {
        height: 100%;
    }

    .content {
        padding: 16px;
    }

    .mode {
        margin-bottom: 16px;
        color: var(--secondary-text-color);
    }

    .period {
        padding: 12px 0;
        border-bottom: 1px solid var(--divider-color);
    }

    h3 {
        margin: 0 0 12px;
        color: var(--primary-text-color);
        font-size: 16px;
    }

    .fields {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
        gap: 12px;
    }

    label {
        display: flex;
        flex-direction: column;
        gap: 6px;
        font-size: 13px;
        color: var(--secondary-text-color);
    }

    input,
    select {
        box-sizing: border-box;
        width: 100%;
        min-height: 40px;
        padding: 8px;
        border: 1px solid var(--divider-color);
        border-radius: 4px;
        background: var(--card-background-color);
        color: var(--primary-text-color);
        font: inherit;
    }

    input:disabled,
    select:disabled {
        opacity: 0.6;
    }

    .actions {
        display: flex;
        justify-content: flex-end;
        gap: 8px;
        padding-top: 16px;
    }

    .error {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 12px;
        color: var(--error-color);
    }

    .message {
        padding: 24px;
    }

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

    .diagnostics pre {
        margin: 0;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        font-size: 12px;
        color: var(--primary-text-color);
    }

    .saved-configurations {
        display: flex;
        flex-direction: column;
        gap: 12px;
        width: 100%;
        box-sizing: border-box;
        padding: 16px 0;
        border-top: 1px solid var(--divider-color);
    }

    .saved-configurations-title {
        color: var(--primary-text-color);
        font-weight: 500;
    }

    .storage-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        width: 100%;
        box-sizing: border-box;
    }

    .storage-row ha-input,
    .storage-row ha-select {
        display: block;
        flex: 1 1 200px;
        min-width: 200px;
        width: 100%;
        box-sizing: border-box;
    }

    .storage-row ha-button {
        flex: 0 0 auto;
    }
`;