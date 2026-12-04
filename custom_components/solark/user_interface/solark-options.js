import { a as e, i as t, n, o as r, r as i, s as a, t as o } from "./decorate-CN7hmmGj.mjs";
// src/components/solark-options.ts
var s = class extends e {
	constructor(...e) {
		super(...e), this._saving = !1;
	}
	willUpdate(e) {
		e.has("options") && this.options && (this._draft = { ...this.options });
	}
	_setBoolean(e, t) {
		let n = t.currentTarget;
		this._draft = {
			...this._draft,
			[e]: n.checked
		};
	}
	_setNumber(e) {
		let t = e.currentTarget;
		this._draft = {
			...this._draft,
			max_registers_per_read: Number(t.value)
		};
	}
	async _save() {
		this._saving = !0, this._error = void 0;
		try {
			let e = await this.hass.callApi("POST", "config/config_entries/options/flow", { handler: this.configEntryId });
			await this.hass.callApi("POST", `config/config_entries/options/flow/${e.flow_id}`, { user_input: this._draft }), this.options = { ...this._draft };
		} catch (e) {
			this._error = String(e);
		} finally {
			this._saving = !1;
		}
	}
	render() {
		return r`
      <ha-card header="SolArk Configuration">
        <div class="content">
          <div class="option">
            <div class="description">
              <div class="name">Read time-of-use registers</div>
              <div class="secondary">
                Enable collection of TOU register data.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.read_time_of_use_registers ?? !1}
              @change=${(e) => this._setBoolean("read_time_of_use_registers", e)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Enable register writes</div>
              <div class="secondary">
                Allow writing supported inverter registers.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.enable_register_writes ?? !1}
              @change=${(e) => this._setBoolean("enable_register_writes", e)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Extended data metrics</div>
              <div class="secondary">
                Collect additional inverter metrics.
              </div>
            </div>

            <ha-switch
              .checked=${this._draft?.extended_data_metrics ?? !1}
              @change=${(e) => this._setBoolean("extended_data_metrics", e)}
            ></ha-switch>
          </div>

          <div class="option">
            <div class="description">
              <div class="name">Maximum registers per read</div>
              <div class="secondary">
                Maximum number of contiguous Modbus registers.
              </div>
            </div>

            <ha-input
              type="number"
              min="1"
              max="125"
              .value=${String(this._draft?.max_registers_per_read ?? 100)}
              @change=${this._setNumber}
            ></ha-input>
          </div>

          ${this._error ? r`<div class="error">${this._error}</div>` : ""}

          <ha-button
            @click=${this._save}
            .disabled=${this._saving}
          >
            Save
          </ha-button>
        </div>
      </ha-card>
    `;
	}
	static {
		this.styles = a`
    ha-card {
      height: 100%;
    }

    .content {
      padding: 16px;
    }

    .option {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 0;
      border-bottom: 1px solid var(--divider-color);
    }

    .description {
      flex: 1;
    }

    .name {
      font-weight: 500;
      color: var(--primary-text-color);
    }

    .secondary {
      font-size: 12px;
      color: var(--secondary-text-color);
      margin-top: 4px;
    }

    ha-input {
      width: 100px;
    }

    ha-button {
      margin-top: 20px;
    }

    .error {
      color: var(--error-color);
      margin-top: 12px;
    }
  `;
	}
};
o([i({ attribute: !1 })], s.prototype, "hass", void 0), o([i()], s.prototype, "configEntryId", void 0), o([i({ attribute: !1 })], s.prototype, "options", void 0), o([n()], s.prototype, "_draft", void 0), o([n()], s.prototype, "_saving", void 0), o([n()], s.prototype, "_error", void 0), s = o([t("solark-options")], s);
export { s as SolArkOptions };

//# sourceMappingURL=solark-options.js.map