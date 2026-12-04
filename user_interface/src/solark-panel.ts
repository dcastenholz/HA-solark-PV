import { LitElement, html, css } from "lit";
import { customElement } from "lit/decorators.js";

@customElement("solark-panel")
export class SolarkPanel extends LitElement {
  static styles = css`
    .banner {
      padding: 24px;
      margin: 16px;
      background: var(--primary-color);
      color: white;
      border-radius: 8px;
      font-size: 20px;
      font-weight: bold;
    }
  `;

  render() {
    return html`
      <div class="banner">
        Sol-Ark Integration
      </div>
    `;
  }
}
