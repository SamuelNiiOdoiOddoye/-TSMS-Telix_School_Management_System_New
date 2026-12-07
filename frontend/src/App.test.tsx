import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";

const admin = {
  id: "14a7c40e-8e33-4dfa-9d0f-1e1f4614fcf6",
  email: "head@example.test",
  first_name: "Ama",
  last_name: "Mensah",
  school: "f271f0ea-e0a6-42c5-b805-3c7db142ea15",
  access_category: "school_administrator" as const,
  official_position: "headteacher_principal",
  custom_position: "",
  permission_profile: "320b8adb-d811-40ed-9e45-ad3a6dd82c7a",
  permissions: ["accounts.manage", "school.view"],
};

describe("sign-in foundation", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows a sign-in form when there is no authenticated session", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Unauthorized" }), {
          status: 403,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByLabelText("School ID")).toBeRequired();
  });

  it("authenticates, displays school scope, and clears the password field", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "Unauthorized" }), {
          status: 403,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ csrfToken: "test-csrf-token" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ user: admin }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.change(await screen.findByLabelText("School ID"), {
      target: { value: admin.school },
    });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: admin.email } });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Only-in-the-form-Password-98!" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: "School workspace" })).toBeInTheDocument();
    expect(screen.getByText(admin.school)).toBeInTheDocument();
    expect(screen.getByText("School Administrator", { selector: "dd" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Create school account" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Password")).not.toBeInTheDocument();
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3));
  });
});
