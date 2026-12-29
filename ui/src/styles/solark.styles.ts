import { css } from 'lit';

export const solarkStyles = css`
	:host {
		display: block;
		padding: 16px;
	}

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

	button[aria-current='page'] {
		color: var(--text-primary-color);
		background: var(--primary-color);
	}

	button:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.error {
		color: var(--error-color);
	}

	.form-control {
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

	.form-control:disabled {
		opacity: 0.6;
	}

	ha-card {
		height: 100%;
	}

	.content {
		padding: 16px;
	}

	h2 {
		margin-top: 0;
	}

	.toolbar {
		display: flex;
		flex-wrap: nowrap;
		gap: 8px;
		margin-bottom: 16px;
		overflow-x: auto;
	}

	.toolbar button {
		flex: 0 0 auto;
		white-space: nowrap;
	}

	.entry-selector {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 0 8px;
	}

	.entry-selector select {
		min-width: 160px;
		max-width: 240px;
		padding: 8px 12px;
		border: 1px solid var(--divider-color);
		border-radius: 8px;
		background: var(--card-background-color);
		color: var(--primary-text-color);
		font: inherit;
	}

	.entry-label {
		padding: 0 8px;
		color: var(--primary-text-color);
		font-size: var(--ha-font-size-m);
		white-space: nowrap;
	}
`;
