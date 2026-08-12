import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import ResultGrid from "./ResultGrid";

const results = [
  { id: 1, filename: "a.png", path: "p/a.png", score: 0.98 },
  { id: 2, filename: "b.png", path: "p/b.png", score: 0.65 },
];

vi.mock("../api", () => ({
  resultSrc: (r: { id: number }) => `/api/images/${r.id}/file`,
}));

describe("ResultGrid", () => {
  it("muestra el número de resultados y el nombre de la query", () => {
    render(<ResultGrid results={results} queryName="query.png" />);
    expect(screen.getByText(/2 resultados/)).toBeInTheDocument();
    expect(screen.getByText("a.png")).toBeInTheDocument();
    expect(screen.getByText("b.png")).toBeInTheDocument();
  });

  it("muestra el porcentaje de similitud", () => {
    render(<ResultGrid results={results} queryName="q" />);
    expect(screen.getByText("98%")).toBeInTheDocument();
    expect(screen.getByText("65%")).toBeInTheDocument();
  });

  it("muestra mensaje vacío sin resultados", () => {
    render(<ResultGrid results={[]} queryName="vacío.png" />);
    expect(screen.getByText(/Sin resultados/)).toBeInTheDocument();
  });
});
