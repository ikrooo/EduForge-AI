import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Sans globals Vitest, Testing Library ne démonte pas les rendus seul.
afterEach(() => cleanup());
