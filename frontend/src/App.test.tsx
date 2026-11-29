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

describe("school workspace", () => {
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

  it("authenticates, opens the dashboard, and clears the password field", async () => {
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

    expect(await screen.findByRole("heading", { name: "Welcome, Ama" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Password")).not.toBeInTheDocument();
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3));
  });

  it("navigates to school records and shows an empty state from the real API", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input);
      if (path.includes("/auth/me/")) {
        return new Response(JSON.stringify({ user: admin }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (path.includes("/school/current/")) {
        return new Response(JSON.stringify({ id: admin.school, name: "Ama School", slug: "ama-school" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click((await screen.findAllByRole("button", { name: "School & branches" }))[0]);
    expect(await screen.findByRole("heading", { name: "School & branches" })).toBeInTheDocument();
    expect(await screen.findByText("No branches to show yet.")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/school/current/",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});
