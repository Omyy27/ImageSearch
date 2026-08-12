import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import UploadBox from "./UploadBox";

function makeFile(name = "foto.png"): File {
  return new File(["x"], name, { type: "image/png" });
}

describe("UploadBox", () => {
  it("llama onSelect con el archivo elegido", () => {
    const onSelect = vi.fn();
    render(<UploadBox onSelect={onSelect} />);
    const input = screen.getByTestId("file-input");
    fireEvent.change(input, { target: { files: [makeFile()] } });
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ name: "foto.png" }));
  });

  it("ignora archivos que no son imágenes", () => {
    const onSelect = vi.fn();
    render(<UploadBox onSelect={onSelect} />);
    const input = screen.getByTestId("file-input");
    fireEvent.change(input, {
      target: { files: [new File(["x"], "nota.txt", { type: "text/plain" })] },
    });
    expect(onSelect).not.toHaveBeenCalled();
  });

  it("muestra indicador de carga cuando está deshabilitado", () => {
    render(<UploadBox onSelect={vi.fn()} disabled />);
    expect(screen.getByText(/Buscando imágenes similares/)).toBeInTheDocument();
  });
});
