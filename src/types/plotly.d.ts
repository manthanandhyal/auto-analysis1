declare module "plotly.js-dist-min" {
  export function react(
    root: HTMLElement,
    data: Array<Record<string, unknown>>,
    layout?: Record<string, unknown>,
    config?: Record<string, unknown>,
  ): Promise<unknown>;

  export function purge(root: HTMLElement): void;

  export function downloadImage(
    root: HTMLElement,
    opts: {
      format: "png" | "svg" | "jpeg" | "webp";
      filename: string;
      width?: number;
      height?: number;
      scale?: number;
    },
  ): Promise<string>;

  export const Plots: {
    resize: (root: HTMLElement) => void;
  };
}
