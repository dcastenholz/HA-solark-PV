import { LitElement, css, html, nothing } from 'lit';
import { property, state } from 'lit/decorators.js';

import type { HomeAssistant } from 'custom-card-helpers';

import './components/solark-time-of-use.js';
import './components/solark-diagnostics.js';

import { getSolArkPanelEntries, type SolArkPanelEntry } from './api/config_entry.js';
import type { OptionsData } from './option-types.js';
import { solarkStyles } from './styles/solark.styles.js';

type PanelView = 'overview' | 'time-of-use' | 'diagnostics';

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
	private _view: PanelView = 'overview';

	@state()
	private _entries: SolArkPanelEntry[] = [];

	@state()
	private _selectedEntryId?: string;

	@state()
	private _entryError?: string;

	@state()
	private _loadingEntry = false;

	static styles = [
		solarkStyles,
		css`
			:host {
				display: block;
				height: 100%;
				padding: 0;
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
				border-radius: 8px;
				border: 1px solid var(--divider-color);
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
		`,
	];

	private get _entry(): SolArkPanelEntry | undefined {
		return this._entries.find((entry) => entry.entry_id === this._selectedEntryId);
	}

	protected updated(changed: Map<string, unknown>) {
		if (changed.has('hass') && this.hass && !this._entries.length && !this._entryError) {
			void this._loadEntries();
		}
	}

	private async _loadEntries() {
		if (!this.hass || this._loadingEntry) return;

		this._loadingEntry = true;

		try {
			const entries = await getSolArkPanelEntries(this.hass);

			this._entries = entries;

			if (!entries.some((entry) => entry.entry_id === this._selectedEntryId)) {
				this._selectedEntryId = entries[0]?.entry_id;
			}
		} catch (error) {
			this._entryError = `Could not load Sol-Ark options: ${String(error)}`;
		} finally {
			this._loadingEntry = false;
		}
	}

	private _handleEntrySelect(event: Event) {
		const select = event.currentTarget as HTMLSelectElement;
		this._selectedEntryId = select.value;

		if (!this._entry?.options.read_time_of_use_registers && this._view === 'time-of-use') {
			this._view = 'overview';
		}
	}

	private _showOptions = (): void => {
		if (!this.hass || !this._entry) return;

		this.dispatchEvent(
			new CustomEvent('show-dialog', {
				bubbles: true,
				composed: true,
				detail: {
					dialogTag: 'dialog-solark-options',
					dialogImport: () => import('./dialogs/solark-options-dialog.js'),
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
		const entry = this._entry;

		if (!entry) return;

		this._entries = this._entries.map((candidate) =>
			candidate.entry_id === entry.entry_id ? { ...candidate, options } : candidate,
		);

		if (!options.read_time_of_use_registers && this._view === 'time-of-use') {
			this._view = 'overview';
		}
	}

	private _handleTabShow(event: TabShowEvent) {
		const view = event.detail.name;

		if (['overview', 'time-of-use', 'diagnostics'].includes(view)) {
			this._view = view as PanelView;
		}
	}

	private _handleMenuSelect(event: MenuSelectEvent) {
		switch (event.detail.item.value) {
			case 'reload-ui':
				window.location.reload();
				break;
		}
	}

	private _renderEntrySelector() {
		if (!this._entries.length) return nothing;

		if (this._entries.length === 1) {
			return html`
				<div class="entry-selector">
					<span class="entry-label">${this._entries[0].title}</span>
				</div>
			`;
		}

		return html`
			<div class="entry-selector">
				<label for="solark-entry-select">Inverter:</label>
				<select
					id="solark-entry-select"
					aria-label="Select inverter"
					.value=${this._selectedEntryId ?? ''}
					@change=${this._handleEntrySelect}
				>
					${this._entries.map(
						(entry) => html` <option value=${entry.entry_id}>${entry.title}</option> `,
					)}
				</select>
			</div>
		`;
	}

	private _renderHeader(showTimeOfUse: boolean) {
		return html`
			<ha-top-app-bar-fixed .narrow=${this.narrow}>
				<div slot="title">Sol-Ark</div>

				<div slot="actionItems">${this._renderEntrySelector()}</div>

				<ha-icon-button
					slot="actionItems"
					.label=${'Options'}
					.disabled=${!this._entry}
					@click=${this._showOptions}
				>
					<ha-icon icon="mdi:cog-outline"></ha-icon>
				</ha-icon-button>

				<ha-dropdown slot="actionItems" placement="bottom-end" @wa-select=${this._handleMenuSelect}>
					<ha-icon-button
						slot="trigger"
						.path=${'M12,8A2,2 0 1,0 12,12A2,2 0 1,0 12,8 M12,2A2,2 0 1,0 12,6A2,2 0 1,0 12,2 M12,14A2,2 0 1,0 12,18A2,2 0 1,0 12,14'}
						.label=${'Menu'}
					></ha-icon-button>

					<ha-dropdown-item value="reload-ui"> Reload UI files </ha-dropdown-item>
				</ha-dropdown>

				${this._renderNavigation(showTimeOfUse)} ${this._renderContent(showTimeOfUse)}
			</ha-top-app-bar-fixed>
		`;
	}

	private _renderNavigation(showTimeOfUse: boolean) {
		const views: { id: PanelView; label: string }[] = [{ id: 'overview', label: 'Overview' }];

		if (showTimeOfUse) {
			views.push({ id: 'time-of-use', label: 'Time of Use' });
		}

		views.push({
			id: 'diagnostics',
			label: 'Diagnostics',
		});

		return html`
			<ha-tab-group slot="subRow" .active=${this._view} @wa-tab-show=${this._handleTabShow}>
				${views.map(
					({ id, label }) => html`
						<ha-tab-group-tab slot="nav" panel=${id} .active=${this._view === id}>
							${label}
						</ha-tab-group-tab>
					`,
				)}
			</ha-tab-group>
		`;
	}

	private _renderContent(showTimeOfUse: boolean) {
		console.log(
			'Sol-Ark register writes:',
			this._entry?.entry_id,
			this._entry?.options.enable_register_writes,
		);

		if (this._loadingEntry) {
			return html`<div class="banner">Loading Sol-Ark settings…</div>`;
		}

		if (this._entryError) {
			return html`<div class="banner">${this._entryError}</div>`;
		}

		if (!this._entries.length || !this._entry || !this.hass) {
			return html`<div class="banner">No Sol-Ark configuration entries found.</div>`;
		}

		return html`
			${this._view === 'overview' ? html`<div class="banner">Sol-Ark Integration</div>` : nothing}
			${this._view === 'time-of-use' && showTimeOfUse
				? html`
						<solark-time-of-use
							.hass=${this.hass}
							.configEntryId=${this._entry.entry_id}
							.active=${true}
							.readOnly=${this._entry.options.enable_register_writes !== true}
						></solark-time-of-use>
					`
				: nothing}
			${this._view === 'diagnostics'
				? html`
						<solark-diagnostics
							.hass=${this.hass}
							.configEntryId=${this._entry.entry_id}
						></solark-diagnostics>
					`
				: nothing}
		`;
	}

	protected render() {
		const showTimeOfUse = this._entry?.options.read_time_of_use_registers === true;

		return this._renderHeader(showTimeOfUse);
	}
}

if (!customElements.get('solark-panel')) {
	customElements.define('solark-panel', SolarkPanel);
}
