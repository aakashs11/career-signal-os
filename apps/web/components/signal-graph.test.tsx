// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SignalGraph, type SignalGraphAction } from "./signal-graph";

afterEach(() => cleanup());

describe("SignalGraph", () => {
  it("renders each source as a clickable control", () => {
    render(<SignalGraph onSelect={() => undefined} />);

    for (const label of ["Search", "Jobs", "News", "Reddit", "Portals", "Queue"]) {
      expect(screen.getByRole("button", { name: `${label} signal` })).toBeTruthy();
    }
  });

  it("emits the selected graph action", () => {
    const onSelect = vi.fn<(action: SignalGraphAction) => void>();
    render(<SignalGraph onSelect={onSelect} />);

    fireEvent.click(screen.getByRole("button", { name: "Reddit signal" }));
    fireEvent.click(screen.getByRole("button", { name: "Queue signal" }));

    expect(onSelect).toHaveBeenNthCalledWith(1, "reddit");
    expect(onSelect).toHaveBeenNthCalledWith(2, "queue");
  });
});
