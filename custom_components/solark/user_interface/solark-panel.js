import "./solark-options.js";

class SolArkPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
  }

  set hass(hass) {
    this._hass = hass;
    this.render();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this.render();
  }

  set panel(panel) {
    this._panel = panel;
    this.render();
  }

  render() {
    if (!this._hass) {
      html`
        <solark-options
          .hass=${this.hass}
          .configEntryId=${this.configEntryId}
          .options=${this.options}
        ></solark-options>
      `
      return;
    }

    const entities = Object.values(this._hass.states)
      .filter((state) => state.entity_id.startsWith("sensor.solark_"));

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          padding: 24px;
          color: var(--primary-text-color);
        }

        .card {
          padding: 16px;
          margin-bottom: 16px;
          border-radius: 12px;
          background: var(--card-background-color);
        }
      </style>

      <h1>Sol-Ark</h1>

      <div class="card">
        <h2>Sol-Ark sensors</h2>
        ${entities.map((entity) => `
          <p>
            ${entity.attributes.friendly_name || entity.entity_id}:
            ${entity.state}
          </p>
        `).join("")}
      </div>
    `;
  }
}

customElements.define("solark-panel", SolArkPanel);