export type OptionValue = boolean | number;
export type OptionsData = Record<string, OptionValue>;

export interface OptionDefinition {
  key: string;
  type: "boolean" | "number";
  default: OptionValue;
  min?: number;
  max?: number;
}

export interface OptionsResponse {
  options: OptionsData;
  definitions: OptionDefinition[];
}
