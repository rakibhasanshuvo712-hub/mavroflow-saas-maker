import * as React from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Button } from "@/components/ui/button";
import { Alert, Badge } from "@/components/ui/feedback";
import { StepProgress } from "@/components/ui/patterns";
import { ThemeProvider } from "@/components/providers/theme-provider";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { PasswordChecklist, PasswordInput } from "@/components/ui/password-field";
import { formatRelativeDate } from "@/lib/utils";
import {
  CAPABILITY_OPTIONS,
  CHANNEL_OPTIONS,
  GOAL_OPTIONS,
  POPULAR_STARTERS,
  SAMPLE_BUSINESS_INFO,
  STATUS_META,
  TONE_OPTIONS,
} from "@/lib/phase2-meta";

describe("MavroFlow Design System components", () => {
  it("disables button and shows spinner when loading", async () => {
    const onClick = vi.fn();
    render(
      <Button loading onClick={onClick}>
        Save workspace
      </Button>
    );
    const btn = screen.getByRole("button", { name: /save workspace/i });
    expect(btn).toBeDisabled();
    await userEvent.click(btn);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("renders accessible alert roles for danger vs info", () => {
    render(
      <>
        <Alert variant="danger" title="Problem">
          Something went wrong.
        </Alert>
        <Alert variant="info" title="Tip">
          No coding needed.
        </Alert>
        <Badge variant="accent">Phase 1</Badge>
      </>
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Something went wrong.");
    expect(screen.getByRole("status")).toHaveTextContent("No coding needed.");
    expect(screen.getByText("Phase 1")).toBeInTheDocument();
  });

  it("marks active step with aria-current and handles click navigation", async () => {
    const onStepClick = vi.fn();
    render(
      <StepProgress
        steps={[{ label: "Goal" }, { label: "Channels" }, { label: "Test" }]}
        currentStep={2}
        onStepClick={onStepClick}
      />
    );
    const active = screen.getByText("Channels").closest("li");
    expect(active).toHaveAttribute("aria-current", "step");
    await userEvent.click(screen.getByRole("button", { name: /test/i }));
    expect(onStepClick).toHaveBeenCalledWith(3);
  });

  it("toggles theme preference and updates documentElement class", async () => {
    Object.defineProperty(window, "matchMedia", {
      writable: true,
      value: vi.fn().mockImplementation(() => ({
        matches: false,
        media: "(prefers-color-scheme: dark)",
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      })),
    });

    render(
      <ThemeProvider>
        <ThemeToggle />
      </ThemeProvider>
    );

    const darkBtn = screen.getByRole("button", { name: /dark/i });
    await userEvent.click(darkBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(window.localStorage.getItem("mavroflow-theme")).toBe("dark");

    const lightBtn = screen.getByRole("button", { name: /light/i });
    await userEvent.click(lightBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  it("formats recent timestamps in plain language", () => {
    expect(formatRelativeDate(new Date().toISOString())).toBe("Just now");
    const fiveMinsAgo = new Date(Date.now() - 5 * 60 * 1000).toISOString();
    expect(formatRelativeDate(fiveMinsAgo)).toBe("5 mins ago");
  });

  it("exposes beginner-friendly Phase 2 builder options without jargon", () => {
    expect(GOAL_OPTIONS).toHaveLength(7);
    expect(CHANNEL_OPTIONS).toHaveLength(5);
    expect(CAPABILITY_OPTIONS).toHaveLength(9);
    expect(TONE_OPTIONS).toHaveLength(4);
    expect(POPULAR_STARTERS).toHaveLength(3);
    expect(SAMPLE_BUSINESS_INFO.business_description.toLowerCase()).toContain("sample");
    expect(SAMPLE_BUSINESS_INFO.faqs.length).toBeGreaterThan(10);
    expect(STATUS_META.ready_for_testing.label).toBe("Ready for Testing");
  });

  it("toggles password visibility and tracks live password requirements", async () => {
    const Wrapper = () => {
      const [val, setVal] = React.useState("abc");
      return (
        <>
          <PasswordInput
            aria-label="Password"
            value={val}
            onChange={(e) => setVal(e.target.value)}
          />
          <PasswordChecklist password={val} />
        </>
      );
    };
    render(<Wrapper />);
    const input = screen.getByLabelText("Password");
    expect(input).toHaveAttribute("type", "password");
    await userEvent.click(screen.getByRole("button", { name: /show password/i }));
    expect(input).toHaveAttribute("type", "text");
    await userEvent.type(input, "def123");
    expect(screen.getByText(/at least 8 characters/i)).toHaveClass("text-success");
    expect(screen.getByText(/at least one number/i)).toHaveClass("text-success");
  });
});
