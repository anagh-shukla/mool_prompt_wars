import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { UiProvider, useUi } from "@/lib/i18n/context";

function TestHarness() {
  const { locale, toggleLocale, theme, toggleTheme, t } = useUi();
  return (
    <div>
      <span data-testid="locale">{locale}</span>
      <span data-testid="theme">{theme}</span>
      <span data-testid="title">{t("appTitle")}</span>
      <button type="button" onClick={toggleLocale}>
        {t("langToggle")}
      </button>
      <button type="button" onClick={toggleTheme}>
        theme
      </button>
    </div>
  );
}

describe("UiProvider i18n and theme", () => {
  it("switches between en and hi and updates document lang", () => {
    render(
      <UiProvider>
        <TestHarness />
      </UiProvider>,
    );
    expect(screen.getByTestId("locale")).toHaveTextContent("en");
    expect(document.documentElement.lang).toBe("en");

    fireEvent.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(screen.getByTestId("locale")).toHaveTextContent("hi");
    expect(document.documentElement.lang).toBe("hi");
    expect(screen.getByTestId("title")).toHaveTextContent("मूल (MOOL)");

    fireEvent.click(screen.getByRole("button", { name: "theme" }));
    expect(screen.getByTestId("theme")).toHaveTextContent("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });
});
