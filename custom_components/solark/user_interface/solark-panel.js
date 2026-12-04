import { a as e, i as t, o as n, s as r, t as i } from "./decorate-CN7hmmGj.mjs";
// src/solark-panel.ts
var a = class extends e {
	static {
		this.styles = r`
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
	}
	render() {
		return n`
      <div class="banner">
        Sol-Ark Integration
      </div>
    `;
	}
};
a = i([t("solark-panel")], a);
export { a as SolarkPanel };

//# sourceMappingURL=solark-panel.js.map